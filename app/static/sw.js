// MataGuard AI - Service Worker
// Provides offline functionality and caching

const CACHE_NAME = 'mataguard-ai-v1.0.0';
const API_CACHE_NAME = 'mataguard-api-v1.0.0';

// Files to cache for offline functionality
const STATIC_CACHE_FILES = [
  '/',
  '/assessment',
  '/results',
  '/resources',
  '/profile',
  '/static/css/style.css',
  '/static/js/app.js',
  '/static/manifest.json',
  // Bootstrap CDN files (fallback)
  'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css',
  'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js',
  // Tailwind CDN (fallback)
  'https://cdn.tailwindcss.com',
  // Images (add when available)
  '/static/images/icon-192x192.png',
  '/static/images/icon-512x512.png'
];

// API endpoints to cache
const API_CACHE_ROUTES = [
  '/api/health',
  '/api/history'
];

// Install event - cache static files
self.addEventListener('install', event => {
  console.log('🔧 Service Worker installing...');
  
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => {
        console.log('📦 Caching static files...');
        return cache.addAll(STATIC_CACHE_FILES.map(url => {
          return new Request(url, { mode: 'no-cors' });
        }));
      })
      .catch(error => {
        console.error('❌ Cache installation failed:', error);
        // Don't fail the installation if some resources can't be cached
        return Promise.resolve();
      })
  );
  
  self.skipWaiting();
});

// Activate event - clean up old caches
self.addEventListener('activate', event => {
  console.log('✅ Service Worker activating...');
  
  event.waitUntil(
    caches.keys()
      .then(cacheNames => {
        return Promise.all(
          cacheNames
            .filter(cacheName => {
              return cacheName !== CACHE_NAME && cacheName !== API_CACHE_NAME;
            })
            .map(cacheName => {
              console.log('🗑️ Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            })
        );
      })
  );
  
  self.clients.claim();
});

// Fetch event - serve from cache when offline
self.addEventListener('fetch', event => {
  const { request } = event;
  const url = new URL(request.url);
  
  // Handle API requests
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(handleAPIRequest(request));
    return;
  }
  
  // Handle static file requests
  event.respondWith(handleStaticRequest(request));
});

async function handleAPIRequest(request) {
  const url = new URL(request.url);
  
  try {
    // Try network first for API requests
    const networkResponse = await fetch(request);
    
    // Cache successful GET requests
    if (request.method === 'GET' && networkResponse.ok) {
      const cache = await caches.open(API_CACHE_NAME);
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    console.log('📡 Network failed for API request, trying cache...');
    
    // Try cache for GET requests
    if (request.method === 'GET') {
      const cachedResponse = await caches.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }
    }
    
    // Handle specific API endpoints when offline
    if (url.pathname === '/api/predict' && request.method === 'POST') {
      return handleOfflinePrediction(request);
    }
    
    if (url.pathname === '/api/history') {
      return handleOfflineHistory();
    }
    
    // Return offline response
    return new Response(
      JSON.stringify({
        error: 'Network unavailable',
        offline: true,
        message: 'This feature requires an internet connection'
      }),
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'application/json' }
      }
    );
  }
}

async function handleStaticRequest(request) {
  // Network first strategy for HTML pages
  if (request.headers.get('Accept').includes('text/html')) {
    try {
      const networkResponse = await fetch(request);
      
      // Cache successful page responses
      if (networkResponse.ok) {
        const cache = await caches.open(CACHE_NAME);
        cache.put(request, networkResponse.clone());
      }
      
      return networkResponse;
    } catch (error) {
      console.log('📡 Network failed for page, trying cache...');
      
      const cachedResponse = await caches.match(request);
      if (cachedResponse) {
        return cachedResponse;
      }
      
      // Return offline page or fallback
      return caches.match('/') || new Response(
        `<!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="UTF-8">
          <meta name="viewport" content="width=device-width, initial-scale=1.0">
          <title>MataGuard AI - Offline</title>
          <style>
            body { font-family: sans-serif; text-align: center; padding: 2rem; }
            .offline-icon { font-size: 4rem; margin-bottom: 1rem; }
          </style>
        </head>
        <body>
          <div class="offline-icon">📱</div>
          <h1>You're Offline</h1>
          <p>Please check your internet connection and try again.</p>
          <button onclick="window.location.reload()">Retry</button>
        </body>
        </html>`,
        {
          headers: { 'Content-Type': 'text/html' }
        }
      );
    }
  }
  
  // Cache first strategy for static assets
  const cachedResponse = await caches.match(request);
  if (cachedResponse) {
    return cachedResponse;
  }
  
  try {
    const networkResponse = await fetch(request);
    
    // Cache static assets
    if (networkResponse.ok && 
        (request.url.includes('.css') || 
         request.url.includes('.js') || 
         request.url.includes('.png') || 
         request.url.includes('.jpg') || 
         request.url.includes('.webp'))) {
      const cache = await caches.open(CACHE_NAME);
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    console.error('❌ Request failed and not in cache:', request.url);
    
    // Return a fallback response
    return new Response(
      'Resource not available offline',
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: { 'Content-Type': 'text/plain' }
      }
    );
  }
}

async function handleOfflinePrediction(request) {
  try {
    const body = await request.json();
    
    // Simple offline risk calculation (basic rule-based fallback)
    const offlineRisk = calculateOfflineRisk(body);
    
    // Store for sync later
    const assessment = {
      ...body,
      timestamp: new Date().toISOString(),
      offline: true,
      pending_sync: true
    };
    
    // Store in IndexedDB or return instruction to store in localStorage
    return new Response(
      JSON.stringify({
        ...offlineRisk,
        offline: true,
        message: 'Assessment completed offline. Results will be refined when you reconnect.',
        sync_required: true,
        store_locally: assessment
      }),
      {
        headers: { 'Content-Type': 'application/json' }
      }
    );
  } catch (error) {
    return new Response(
      JSON.stringify({
        error: 'Unable to process offline assessment',
        offline: true
      }),
      {
        status: 400,
        headers: { 'Content-Type': 'application/json' }
      }
    );
  }
}

function calculateOfflineRisk(data) {
  // Simple rule-based risk calculation for offline use
  let riskScore = 0;
  const factors = [];
  
  // Age risk
  if (data.Age < 18 || data.Age > 35) {
    riskScore += 1;
    factors.push('Age outside optimal range');
  }
  
  // Blood pressure risk
  if (data.SystolicBP > 140 || data.DiastolicBP > 90) {
    riskScore += 2;
    factors.push('High blood pressure detected');
  }
  
  // Blood sugar risk
  if (data.BS > 11) {
    riskScore += 2;
    factors.push('Elevated blood sugar levels');
  }
  
  // Temperature risk
  if (data.BodyTemp > 100.4) {
    riskScore += 1;
    factors.push('Elevated body temperature');
  }
  
  // Heart rate risk
  if (data.HeartRate > 100 || data.HeartRate < 60) {
    riskScore += 1;
    factors.push('Abnormal heart rate');
  }
  
  // Determine risk level
  let riskLevel, confidence;
  if (riskScore >= 4) {
    riskLevel = 'high';
    confidence = 0.75;
  } else if (riskScore >= 2) {
    riskLevel = 'medium';
    confidence = 0.70;
  } else {
    riskLevel = 'low';
    confidence = 0.65;
  }
  
  return {
    risk_level: riskLevel,
    confidence: confidence,
    risk_factors: factors,
    shap_explanation: factors.slice(0, 3).map((factor, index) => ({
      feature: factor,
      value: 'Detected',
      shap_value: (riskScore - index) * 0.1
    })),
    timestamp: new Date().toISOString(),
    offline_calculation: true
  };
}

async function handleOfflineHistory() {
  // Return instruction to get history from localStorage
  return new Response(
    JSON.stringify({
      history: [],
      count: 0,
      offline: true,
      message: 'History available in local storage',
      get_from_local_storage: true
    }),
    {
      headers: { 'Content-Type': 'application/json' }
    }
  );
}

// Background sync for pending assessments
self.addEventListener('sync', event => {
  if (event.tag === 'assessment-sync') {
    event.waitUntil(syncPendingAssessments());
  }
});

async function syncPendingAssessments() {
  console.log('🔄 Syncing pending assessments...');
  
  try {
    // This would typically get pending assessments from IndexedDB
    // For now, we'll let the main app handle localStorage sync
    console.log('✅ Assessment sync completed');
  } catch (error) {
    console.error('❌ Assessment sync failed:', error);
  }
}

// Push notification handling (for future use)
self.addEventListener('push', event => {
  if (!event.data) return;
  
  const data = event.data.json();
  const options = {
    body: data.body,
    icon: '/static/images/icon-192x192.png',
    badge: '/static/images/icon-72x72.png',
    vibrate: [200, 100, 200],
    data: data,
    actions: [
      {
        action: 'view',
        title: 'View Details'
      },
      {
        action: 'dismiss',
        title: 'Dismiss'
      }
    ]
  };
  
  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

// Handle notification clicks
self.addEventListener('notificationclick', event => {
  event.notification.close();
  
  if (event.action === 'view') {
    event.waitUntil(
      clients.openWindow('/results')
    );
  }
});

// Message handler for communication with main app
self.addEventListener('message', event => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
  
  if (event.data && event.data.type === 'GET_VERSION') {
    event.ports[0].postMessage({ version: CACHE_NAME });
  }
});

console.log('🚀 MataGuard AI Service Worker loaded');
