/**
 * MATAGUARD AI - OFFLINE MANAGER
 * Handles offline functionality for rural users
 */

// ============================================
// OFFLINE VARIABLES
// ============================================

let isServiceWorkerRegistered = false;
let syncQueue = [];
let offlineStorage = null;

// Offline storage configuration
const OFFLINE_CONFIG = {
    dbName: 'MataGuardDB',
    version: 1,
    stores: {
        assessments: { keyPath: 'id', autoIncrement: true },
        resources: { keyPath: 'id' },
        cache: { keyPath: 'key' },
        syncQueue: { keyPath: 'id', autoIncrement: true }
    },
    maxAssessments: 50,
    maxCacheAge: 7 * 24 * 60 * 60 * 1000 // 7 days
};

// ============================================
// OFFLINE INITIALIZATION
// ============================================

function initializeOfflineManager() {
    console.log('🔄 Initializing offline manager...');
    
    // Register service worker
    registerServiceWorker();
    
    // Initialize offline storage
    initializeOfflineStorage();
    
    // Setup sync handlers
    setupSyncHandlers();
    
    // Check for pending sync items
    processPendingSyncs();
    
    console.log('✅ Offline manager ready');
}

async function registerServiceWorker() {
    if ('serviceWorker' in navigator) {
        try {
            const registration = await navigator.serviceWorker.register('/static/sw.js');
            console.log('✅ Service Worker registered:', registration.scope);
            
            isServiceWorkerRegistered = true;
            
            // Listen for service worker updates
            registration.addEventListener('updatefound', () => {
                console.log('🔄 Service Worker update found');
                const newWorker = registration.installing;
                
                newWorker.addEventListener('statechange', () => {
                    if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                        showUpdateNotification();
                    }
                });
            });
            
            // Listen for messages from service worker
            navigator.serviceWorker.addEventListener('message', handleServiceWorkerMessage);
            
        } catch (error) {
            console.error('❌ Service Worker registration failed:', error);
        }
    } else {
        console.warn('⚠️ Service Workers not supported');
        enableFallbackOfflineMode();
    }
}

function showUpdateNotification() {
    showToast(
        currentLanguage === 'hi' 
            ? 'ऐप का नया वर्जन उपलब्ध है। पेज रीफ्रेश करें।'
            : 'New app version available. Please refresh the page.',
        'info',
        10000
    );
}

function handleServiceWorkerMessage(event) {
    const { type, data } = event.data;
    
    switch (type) {
        case 'CACHE_UPDATED':
            console.log('📦 Cache updated:', data);
            break;
        case 'OFFLINE_FALLBACK':
            handleOfflineFallback(data);
            break;
        case 'SYNC_SUCCESS':
            console.log('✅ Sync successful:', data);
            break;
        default:
            console.log('📢 Service Worker message:', event.data);
    }
}

// ============================================
// OFFLINE STORAGE (IndexedDB)
// ============================================

async function initializeOfflineStorage() {
    try {
        offlineStorage = await openOfflineDB();
        console.log('✅ Offline storage ready');
        
        // Clean old data
        cleanOldOfflineData();
        
    } catch (error) {
        console.error('❌ Offline storage failed:', error);
        enableFallbackOfflineMode();
    }
}

function openOfflineDB() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open(OFFLINE_CONFIG.dbName, OFFLINE_CONFIG.version);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve(request.result);
        
        request.onupgradeneeded = (event) => {
            const db = event.target.result;
            
            // Create object stores
            Object.entries(OFFLINE_CONFIG.stores).forEach(([storeName, config]) => {
                if (!db.objectStoreNames.contains(storeName)) {
                    const store = db.createObjectStore(storeName, config);
                    
                    // Add indexes for common queries
                    if (storeName === 'assessments') {
                        store.createIndex('timestamp', 'timestamp');
                        store.createIndex('synced', 'synced');
                    } else if (storeName === 'syncQueue') {
                        store.createIndex('timestamp', 'timestamp');
                        store.createIndex('type', 'type');
                    }
                }
            });
        };
    });
}

async function saveOfflineAssessment(assessmentData) {
    if (!offlineStorage) {
        console.warn('⚠️ Offline storage not available');
        return null;
    }
    
    try {
        const assessment = {
            ...assessmentData,
            id: generateUniqueId(),
            timestamp: new Date().toISOString(),
            synced: false,
            offline: true
        };
        
        const transaction = offlineStorage.transaction(['assessments'], 'readwrite');
        const store = transaction.objectStore('assessments');
        
        const request = store.add(assessment);
        
        return new Promise((resolve, reject) => {
            request.onsuccess = () => {
                console.log('✅ Assessment saved offline:', assessment.id);
                
                // Add to sync queue
                queueForSync('assessment', assessment);
                
                resolve(assessment);
            };
            request.onerror = () => reject(request.error);
        });
        
    } catch (error) {
        console.error('❌ Failed to save offline assessment:', error);
        return null;
    }
}

async function getOfflineAssessments() {
    if (!offlineStorage) return [];
    
    try {
        const transaction = offlineStorage.transaction(['assessments'], 'readonly');
        const store = transaction.objectStore('assessments');
        const request = store.getAll();
        
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        
    } catch (error) {
        console.error('❌ Failed to get offline assessments:', error);
        return [];
    }
}

async function saveOfflineResource(resource) {
    if (!offlineStorage) return false;
    
    try {
        const transaction = offlineStorage.transaction(['resources'], 'readwrite');
        const store = transaction.objectStore('resources');
        
        const resourceData = {
            ...resource,
            cached: new Date().toISOString()
        };
        
        const request = store.put(resourceData);
        
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(true);
            request.onerror = () => reject(request.error);
        });
        
    } catch (error) {
        console.error('❌ Failed to save offline resource:', error);
        return false;
    }
}

async function getOfflineResource(id) {
    if (!offlineStorage) return null;
    
    try {
        const transaction = offlineStorage.transaction(['resources'], 'readonly');
        const store = transaction.objectStore('resources');
        const request = store.get(id);
        
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        
    } catch (error) {
        console.error('❌ Failed to get offline resource:', error);
        return null;
    }
}

// ============================================
// SYNC MANAGEMENT
// ============================================

function setupSyncHandlers() {
    // Online event - trigger sync
    window.addEventListener('online', () => {
        setTimeout(processPendingSyncs, 1000);
    });
    
    // Background sync support
    if ('serviceWorker' in navigator && 'sync' in window.ServiceWorkerRegistration.prototype) {
        navigator.serviceWorker.ready.then(registration => {
            return registration.sync.register('background-sync');
        }).catch(error => {
            console.warn('⚠️ Background sync not supported:', error);
        });
    }
}

async function queueForSync(type, data) {
    const syncItem = {
        type: type,
        data: data,
        timestamp: new Date().toISOString(),
        attempts: 0,
        maxAttempts: 3
    };
    
    // Save to IndexedDB
    if (offlineStorage) {
        try {
            const transaction = offlineStorage.transaction(['syncQueue'], 'readwrite');
            const store = transaction.objectStore('syncQueue');
            await store.add(syncItem);
        } catch (error) {
            console.error('❌ Failed to queue sync item:', error);
        }
    }
    
    // Add to memory queue as fallback
    syncQueue.push(syncItem);
    
    console.log(`📤 Queued for sync: ${type}`);
}

async function processPendingSyncs() {
    if (!navigator.onLine) {
        console.log('📴 Offline - skipping sync');
        return;
    }
    
    console.log('🔄 Processing pending syncs...');
    
    // Get sync items from IndexedDB
    const syncItems = await getSyncQueue();
    
    for (const item of syncItems) {
        try {
            const success = await syncItem(item);
            
            if (success) {
                await removeSyncItem(item.id);
                console.log(`✅ Synced: ${item.type}`);
            } else {
                // Increment attempts
                item.attempts++;
                if (item.attempts >= item.maxAttempts) {
                    console.error(`❌ Max sync attempts reached for: ${item.type}`);
                    await removeSyncItem(item.id);
                } else {
                    await updateSyncItem(item);
                }
            }
            
        } catch (error) {
            console.error(`❌ Sync failed for ${item.type}:`, error);
            
            item.attempts++;
            if (item.attempts >= item.maxAttempts) {
                await removeSyncItem(item.id);
            } else {
                await updateSyncItem(item);
            }
        }
    }
    
    console.log('✅ Sync processing complete');
}

async function syncItem(item) {
    switch (item.type) {
        case 'assessment':
            return await syncAssessment(item.data);
        case 'analytics':
            return await syncAnalytics(item.data);
        case 'emergency_log':
            return await syncEmergencyLog(item.data);
        default:
            console.warn('⚠️ Unknown sync type:', item.type);
            return false;
    }
}

async function syncAssessment(assessmentData) {
    try {
        const response = await fetch('/api/predict', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                ...assessmentData,
                offline: true,
                syncTimestamp: new Date().toISOString()
            })
        });
        
        if (response.ok) {
            // Mark as synced in offline storage
            if (offlineStorage) {
                const transaction = offlineStorage.transaction(['assessments'], 'readwrite');
                const store = transaction.objectStore('assessments');
                
                const updatedAssessment = {
                    ...assessmentData,
                    synced: true,
                    syncedAt: new Date().toISOString()
                };
                
                await store.put(updatedAssessment);
            }
            
            return true;
        }
        
        return false;
        
    } catch (error) {
        console.error('❌ Assessment sync failed:', error);
        return false;
    }
}

async function syncAnalytics(analyticsData) {
    try {
        const response = await fetch('/api/analytics', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(analyticsData)
        });
        
        return response.ok;
        
    } catch (error) {
        console.error('❌ Analytics sync failed:', error);
        return false;
    }
}

async function syncEmergencyLog(logData) {
    try {
        const response = await fetch('/api/log-emergency', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(logData)
        });
        
        return response.ok;
        
    } catch (error) {
        console.error('❌ Emergency log sync failed:', error);
        return false;
    }
}

async function getSyncQueue() {
    if (!offlineStorage) return syncQueue;
    
    try {
        const transaction = offlineStorage.transaction(['syncQueue'], 'readonly');
        const store = transaction.objectStore('syncQueue');
        const request = store.getAll();
        
        return new Promise((resolve, reject) => {
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        
    } catch (error) {
        console.error('❌ Failed to get sync queue:', error);
        return syncQueue;
    }
}

async function removeSyncItem(itemId) {
    if (!offlineStorage) {
        syncQueue = syncQueue.filter(item => item.id !== itemId);
        return;
    }
    
    try {
        const transaction = offlineStorage.transaction(['syncQueue'], 'readwrite');
        const store = transaction.objectStore('syncQueue');
        await store.delete(itemId);
        
    } catch (error) {
        console.error('❌ Failed to remove sync item:', error);
    }
}

async function updateSyncItem(item) {
    if (!offlineStorage) {
        const index = syncQueue.findIndex(i => i.id === item.id);
        if (index !== -1) {
            syncQueue[index] = item;
        }
        return;
    }
    
    try {
        const transaction = offlineStorage.transaction(['syncQueue'], 'readwrite');
        const store = transaction.objectStore('syncQueue');
        await store.put(item);
        
    } catch (error) {
        console.error('❌ Failed to update sync item:', error);
    }
}

// ============================================
// OFFLINE FALLBACK FUNCTIONS
// ============================================

function enableFallbackOfflineMode() {
    console.log('📴 Enabling fallback offline mode');
    
    // Use localStorage for basic offline functionality
    window.offlineMode = {
        saveAssessment: saveAssessmentToLocalStorage,
        getAssessments: getAssessmentsFromLocalStorage,
        queueSync: queueSyncToLocalStorage
    };
}

function saveAssessmentToLocalStorage(assessmentData) {
    try {
        const assessment = {
            ...assessmentData,
            id: generateUniqueId(),
            timestamp: new Date().toISOString(),
            offline: true,
            synced: false
        };
        
        let assessments = JSON.parse(localStorage.getItem('offlineAssessments') || '[]');
        assessments.push(assessment);
        
        // Keep only last 10 assessments to avoid storage limits
        if (assessments.length > 10) {
            assessments = assessments.slice(-10);
        }
        
        localStorage.setItem('offlineAssessments', JSON.stringify(assessments));
        
        // Queue for sync
        queueSyncToLocalStorage('assessment', assessment);
        
        return assessment;
        
    } catch (error) {
        console.error('❌ Failed to save to localStorage:', error);
        return null;
    }
}

function getAssessmentsFromLocalStorage() {
    try {
        return JSON.parse(localStorage.getItem('offlineAssessments') || '[]');
    } catch (error) {
        console.error('❌ Failed to get from localStorage:', error);
        return [];
    }
}

function queueSyncToLocalStorage(type, data) {
    try {
        let syncQueue = JSON.parse(localStorage.getItem('syncQueue') || '[]');
        
        syncQueue.push({
            type: type,
            data: data,
            timestamp: new Date().toISOString(),
            attempts: 0
        });
        
        // Keep only last 20 sync items
        if (syncQueue.length > 20) {
            syncQueue = syncQueue.slice(-20);
        }
        
        localStorage.setItem('syncQueue', JSON.stringify(syncQueue));
        
    } catch (error) {
        console.error('❌ Failed to queue sync to localStorage:', error);
    }
}

// ============================================
// OFFLINE ASSESSMENT HANDLING
// ============================================

async function handleOfflineAssessment(assessmentData) {
    console.log('📴 Handling offline assessment...');
    
    // Save assessment offline
    const savedAssessment = await saveOfflineAssessment(assessmentData);
    
    if (!savedAssessment) {
        throw new Error('Failed to save assessment offline');
    }
    
    // Generate offline result
    const offlineResult = generateOfflineResult(assessmentData);
    
    // Mark as offline result
    offlineResult.offline = true;
    offlineResult.assessmentId = savedAssessment.id;
    offlineResult.timestamp = savedAssessment.timestamp;
    
    return offlineResult;
}

function generateOfflineResult(assessmentData) {
    // Basic rule-based assessment for offline mode
    try {
        const age = parseFloat(assessmentData.Age);
        const systolic = parseFloat(assessmentData.SystolicBP);
        const diastolic = parseFloat(assessmentData.DiastolicBP);
        const bloodSugar = parseFloat(assessmentData.BS);
        const heartRate = parseFloat(assessmentData.HeartRate);
        const bodyTemp = parseFloat(assessmentData.BodyTemp);
        
        let riskScore = 0;
        const riskFactors = [];
        
        // Age risk
        if (age < 18 || age > 35) {
            riskScore += 1;
            riskFactors.push({
                factor: 'Age',
                risk: age < 18 ? 'Too young' : 'Advanced maternal age',
                severity: 'medium'
            });
        }
        
        // Blood pressure risk
        if (systolic > 140 || diastolic > 90) {
            riskScore += 2;
            riskFactors.push({
                factor: 'Blood Pressure',
                risk: 'High blood pressure',
                severity: 'high'
            });
        } else if (systolic < 90 || diastolic < 60) {
            riskScore += 1;
            riskFactors.push({
                factor: 'Blood Pressure',
                risk: 'Low blood pressure',
                severity: 'medium'
            });
        }
        
        // Blood sugar risk (convert to mg/dL if needed)
        const bsMgDl = bloodSugar > 25 ? bloodSugar : bloodSugar * 18;
        if (bsMgDl > 180) {
            riskScore += 2;
            riskFactors.push({
                factor: 'Blood Sugar',
                risk: 'High blood sugar',
                severity: 'high'
            });
        } else if (bsMgDl < 70) {
            riskScore += 1;
            riskFactors.push({
                factor: 'Blood Sugar',
                risk: 'Low blood sugar',
                severity: 'medium'
            });
        }
        
        // Heart rate risk
        if (heartRate > 100 || heartRate < 60) {
            riskScore += 1;
            riskFactors.push({
                factor: 'Heart Rate',
                risk: heartRate > 100 ? 'Fast heart rate' : 'Slow heart rate',
                severity: 'medium'
            });
        }
        
        // Body temperature risk
        const tempC = bodyTemp > 50 ? (bodyTemp - 32) * 5/9 : bodyTemp;
        if (tempC > 37.5) {
            riskScore += 2;
            riskFactors.push({
                factor: 'Body Temperature',
                risk: 'Fever',
                severity: 'high'
            });
        }
        
        // Determine risk level
        let riskLevel, confidence;
        if (riskScore >= 4) {
            riskLevel = 'high risk';
            confidence = 0.8;
        } else if (riskScore >= 2) {
            riskLevel = 'mid risk';
            confidence = 0.7;
        } else {
            riskLevel = 'low risk';
            confidence = 0.6;
        }
        
        return {
            success: true,
            risk_level: riskLevel,
            confidence: confidence,
            prediction_probabilities: {
                'low risk': riskLevel === 'low risk' ? 0.7 : 0.2,
                'mid risk': riskLevel === 'mid risk' ? 0.6 : 0.3,
                'high risk': riskLevel === 'high risk' ? 0.8 : 0.1
            },
            shap_explanation: [
                {
                    feature: 'Age',
                    value: age,
                    importance: 0.2,
                    shap_value: age < 18 || age > 35 ? 0.1 : -0.1
                },
                {
                    feature: 'SystolicBP',
                    value: systolic,
                    importance: 0.3,
                    shap_value: systolic > 140 ? 0.2 : -0.1
                },
                {
                    feature: 'BS',
                    value: bloodSugar,
                    importance: 0.25,
                    shap_value: bsMgDl > 180 ? 0.15 : -0.05
                }
            ],
            risk_factors: riskFactors,
            input_data: assessmentData,
            offline_mode: true,
            disclaimer: currentLanguage === 'hi' 
                ? 'यह ऑफलाइन मूल्यांकन है। बेहतर परिणाम के लिए इंटरनेट कनेक्शन के साथ दोबारा जांच कराएं।'
                : 'This is an offline assessment. For better results, please retake when internet connection is available.'
        };
        
    } catch (error) {
        console.error('❌ Offline result generation failed:', error);
        
        return {
            success: true,
            risk_level: 'mid risk',
            confidence: 0.5,
            prediction_probabilities: {
                'low risk': 0.3,
                'mid risk': 0.4,
                'high risk': 0.3
            },
            shap_explanation: [],
            risk_factors: [],
            input_data: assessmentData,
            offline_mode: true,
            error: 'Could not process all data',
            disclaimer: currentLanguage === 'hi' 
                ? 'ऑफलाइन मोड में सीमित जांच। डॉक्टर से सलाह लें।'
                : 'Limited offline assessment. Please consult a doctor.'
        };
    }
}

// ============================================
// CLEANUP FUNCTIONS
// ============================================

async function cleanOldOfflineData() {
    if (!offlineStorage) return;
    
    try {
        const cutoffDate = new Date();
        cutoffDate.setTime(cutoffDate.getTime() - OFFLINE_CONFIG.maxCacheAge);
        
        // Clean old assessments
        const assessmentTransaction = offlineStorage.transaction(['assessments'], 'readwrite');
        const assessmentStore = assessmentTransaction.objectStore('assessments');
        const assessmentIndex = assessmentStore.index('timestamp');
        
        const assessmentRequest = assessmentIndex.openCursor(IDBKeyRange.upperBound(cutoffDate.toISOString()));
        
        assessmentRequest.onsuccess = (event) => {
            const cursor = event.target.result;
            if (cursor) {
                cursor.delete();
                cursor.continue();
            }
        };
        
        // Clean old sync queue items
        const syncTransaction = offlineStorage.transaction(['syncQueue'], 'readwrite');
        const syncStore = syncTransaction.objectStore('syncQueue');
        const syncIndex = syncStore.index('timestamp');
        
        const syncRequest = syncIndex.openCursor(IDBKeyRange.upperBound(cutoffDate.toISOString()));
        
        syncRequest.onsuccess = (event) => {
            const cursor = event.target.result;
            if (cursor) {
                cursor.delete();
                cursor.continue();
            }
        };
        
        console.log('🧹 Cleaned old offline data');
        
    } catch (error) {
        console.error('❌ Failed to clean old data:', error);
    }
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

function getOfflineStorageUsage() {
    if ('storage' in navigator && 'estimate' in navigator.storage) {
        return navigator.storage.estimate();
    }
    return Promise.resolve({ usage: 0, quota: 0 });
}

async function clearOfflineData() {
    try {
        // Clear IndexedDB
        if (offlineStorage) {
            const stores = ['assessments', 'resources', 'cache', 'syncQueue'];
            
            for (const storeName of stores) {
                const transaction = offlineStorage.transaction([storeName], 'readwrite');
                const store = transaction.objectStore(storeName);
                await store.clear();
            }
        }
        
        // Clear localStorage fallback
        localStorage.removeItem('offlineAssessments');
        localStorage.removeItem('syncQueue');
        
        console.log('🧹 Cleared all offline data');
        return true;
        
    } catch (error) {
        console.error('❌ Failed to clear offline data:', error);
        return false;
    }
}

function isOfflineCapable() {
    return isServiceWorkerRegistered && !!offlineStorage;
}

// ============================================
// PUBLIC API
// ============================================

window.offlineManager = {
    initialize: initializeOfflineManager,
    saveAssessment: saveOfflineAssessment,
    getAssessments: getOfflineAssessments,
    handleOfflineAssessment: handleOfflineAssessment,
    processPendingSyncs: processPendingSyncs,
    clearData: clearOfflineData,
    getStorageUsage: getOfflineStorageUsage,
    isCapable: isOfflineCapable
};

// ============================================
// SYNC DATA FUNCTION (EXPORTED)
// ============================================

async function syncOfflineData() {
    console.log('🔄 Starting offline data sync...');
    
    if (!navigator.onLine) {
        console.log('📴 Still offline - sync cancelled');
        return;
    }
    
    // Process pending syncs
    await processPendingSyncs();
    
    // Notify user
    showToast(
        currentLanguage === 'hi' 
            ? 'ऑफलाइन डेटा सिंक हो गया'
            : 'Offline data synchronized',
        'success'
    );
    
    trackEvent('data_sync', 'Offline', 'success');
}

// Export for use by other modules
window.syncOfflineData = syncOfflineData;

console.log('🔄 MataGuard AI Offline Manager - Loaded');
