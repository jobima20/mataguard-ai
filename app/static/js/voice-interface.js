/**
 * MATAGUARD AI - VOICE INTERFACE
 * Voice input/output functionality for rural users
 */

// ============================================
// VOICE VARIABLES
// ============================================

let speechRecognition = null;
let speechSynthesis = null;
let isListening = false;
let isSpeaking = false;
let voiceLanguage = 'hi-IN'; // Default to Hindi

// Voice settings
const VOICE_SETTINGS = {
    'hi': {
        lang: 'hi-IN',
        rate: 0.8,
        pitch: 1.0,
        volume: 1.0
    },
    'en': {
        lang: 'en-IN',
        rate: 0.9,
        pitch: 1.0,
        volume: 1.0
    }
};

// ============================================
// VOICE INITIALIZATION
// ============================================

function initializeVoice() {
    console.log('🎤 Initializing voice interface...');
    
    // Check browser support
    voiceSupported = checkVoiceSupport();
    
    if (voiceSupported) {
        setupSpeechRecognition();
        setupSpeechSynthesis();
        setupVoiceButtons();
        
        console.log('✅ Voice interface ready');
    } else {
        console.warn('❌ Voice interface not supported');
        disableVoiceFeatures();
    }
    
    // Update voice language when language changes
    updateVoiceLanguage();
}

function checkVoiceSupport() {
    const recognition = 'webkitSpeechRecognition' in window || 'SpeechRecognition' in window;
    const synthesis = 'speechSynthesis' in window;
    
    console.log('Voice support:', { recognition, synthesis });
    return recognition && synthesis;
}

function isVoiceSupported() {
    return voiceSupported;
}

// ============================================
// SPEECH RECOGNITION
// ============================================

function setupSpeechRecognition() {
    try {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        speechRecognition = new SpeechRecognition();
        
        speechRecognition.continuous = false;
        speechRecognition.interimResults = false;
        speechRecognition.maxAlternatives = 1;
        speechRecognition.lang = voiceLanguage;
        
        speechRecognition.onstart = handleRecognitionStart;
        speechRecognition.onresult = handleRecognitionResult;
        speechRecognition.onerror = handleRecognitionError;
        speechRecognition.onend = handleRecognitionEnd;
        
    } catch (error) {
        console.error('Speech recognition setup failed:', error);
        voiceSupported = false;
    }
}

function handleRecognitionStart() {
    console.log('🎤 Speech recognition started');
    isListening = true;
    showVoiceFeedback();
    updateVoiceButton(true);
}

function handleRecognitionResult(event) {
    const transcript = event.results[0][0].transcript;
    const confidence = event.results[0][0].confidence;
    
    console.log('🎤 Speech recognized:', { transcript, confidence });
    
    // Process the recognized speech
    processVoiceInput(transcript, confidence);
}

function handleRecognitionError(event) {
    console.error('🎤 Speech recognition error:', event.error);
    
    let errorMessage = '';
    switch (event.error) {
        case 'no-speech':
            errorMessage = currentLanguage === 'hi' 
                ? 'कोई आवाज़ नहीं सुनी गई। कृपया दोबारा कोशिश करें।'
                : 'No speech detected. Please try again.';
            break;
        case 'network':
            errorMessage = currentLanguage === 'hi' 
                ? 'इंटरनेट की समस्या। कृपया कनेक्शन चेक करें।'
                : 'Network error. Please check your connection.';
            break;
        case 'not-allowed':
            errorMessage = currentLanguage === 'hi' 
                ? 'माइक्रोफोन की अनुमति दें।'
                : 'Please allow microphone access.';
            break;
        default:
            errorMessage = currentLanguage === 'hi' 
                ? 'आवाज़ की समस्या। दोबारा कोशिश करें।'
                : 'Voice error. Please try again.';
    }
    
    showToast(errorMessage, 'warning');
    stopVoiceRecognition();
}

function handleRecognitionEnd() {
    console.log('🎤 Speech recognition ended');
    isListening = false;
    hideVoiceFeedback();
    updateVoiceButton(false);
}

function startVoiceRecognition(targetField = null) {
    if (!voiceSupported || isListening) return;
    
    try {
        // Store target field for later use
        speechRecognition.targetField = targetField;
        
        // Update language
        speechRecognition.lang = voiceLanguage;
        
        // Start recognition
        speechRecognition.start();
        
        // Auto-stop after 10 seconds
        setTimeout(() => {
            if (isListening) {
                speechRecognition.stop();
            }
        }, 10000);
        
    } catch (error) {
        console.error('Failed to start speech recognition:', error);
        showToast(
            currentLanguage === 'hi' 
                ? 'आवाज़ शुरू नहीं हो सकी'
                : 'Could not start voice input',
            'error'
        );
    }
}

function stopVoiceRecognition() {
    if (speechRecognition && isListening) {
        speechRecognition.stop();
    }
}

function processVoiceInput(transcript, confidence) {
    const targetField = speechRecognition.targetField;
    
    if (targetField) {
        fillFieldWithVoice(targetField, transcript, confidence);
    } else {
        processGeneralVoiceCommand(transcript);
    }
    
    // Track voice usage
    trackEvent('voice_input', 'Voice', transcript.length);
}

function fillFieldWithVoice(fieldId, transcript, confidence) {
    const field = document.getElementById(fieldId);
    if (!field) return;
    
    const fieldType = field.type || field.tagName.toLowerCase();
    let processedValue = transcript.trim();
    
    switch (fieldType) {
        case 'number':
            processedValue = extractNumberFromText(transcript);
            break;
        case 'select':
            processedValue = matchSelectOption(field, transcript);
            break;
        case 'symptoms':
            processSymptomInput(transcript);
            return;
        default:
            break;
    }
    
    if (processedValue) {
        field.value = processedValue;
        field.classList.remove('is-invalid');
        field.classList.add('is-valid');
        
        // Trigger change event
        field.dispatchEvent(new Event('change', { bubbles: true }));
        
        // Confirm input
        const confirmMessage = currentLanguage === 'hi'
            ? `${processedValue} दर्ज किया गया`
            : `${processedValue} entered`;
        
        speak(confirmMessage);
        showToast(confirmMessage, 'success', 2000);
    } else {
        // Voice input not understood
        const errorMessage = currentLanguage === 'hi'
            ? 'समझ नहीं आया। कृपया दोबारा कोशिश करें।'
            : 'Could not understand. Please try again.';
        
        speak(errorMessage);
        showToast(errorMessage, 'warning');
    }
}

function extractNumberFromText(text) {
    // Extract numbers from Hindi/English text
    const hindiNumbers = {
        'शून्य': '0', 'एक': '1', 'दो': '2', 'तीन': '3', 'चार': '4',
        'पांच': '5', 'छह': '6', 'सात': '7', 'आठ': '8', 'नौ': '9',
        'दस': '10', 'बीस': '20', 'तीस': '30', 'चालीस': '40',
        'पचास': '50', 'साठ': '60', 'सत्तर': '70', 'अस्सी': '80', 'नब्बे': '90'
    };
    
    const englishNumbers = {
        'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
        'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
        'ten': '10', 'twenty': '20', 'thirty': '30', 'forty': '40',
        'fifty': '50', 'sixty': '60', 'seventy': '70', 'eighty': '80', 'ninety': '90'
    };
    
    // First try to extract direct numbers
    const numberMatch = text.match(/\d+/);
    if (numberMatch) {
        return numberMatch[0];
    }
    
    // Try Hindi number words
    for (const [word, number] of Object.entries(hindiNumbers)) {
        if (text.includes(word)) {
            return number;
        }
    }
    
    // Try English number words
    for (const [word, number] of Object.entries(englishNumbers)) {
        if (text.toLowerCase().includes(word)) {
            return number;
        }
    }
    
    return null;
}

function matchSelectOption(selectField, text) {
    const options = Array.from(selectField.options);
    const lowerText = text.toLowerCase();
    
    // Try exact match first
    for (const option of options) {
        if (option.textContent.toLowerCase().includes(lowerText) ||
            lowerText.includes(option.textContent.toLowerCase())) {
            return option.value;
        }
    }
    
    // Try partial match
    for (const option of options) {
        const optionWords = option.textContent.toLowerCase().split(' ');
        const inputWords = lowerText.split(' ');
        
        for (const inputWord of inputWords) {
            for (const optionWord of optionWords) {
                if (inputWord.includes(optionWord) || optionWord.includes(inputWord)) {
                    return option.value;
                }
            }
        }
    }
    
    return null;
}

function processSymptomInput(transcript) {
    const symptoms = {
        'hi': {
            'सिरदर्द': 'headache',
            'सिर दर्द': 'headache',
            'जी मिचलाना': 'nausea',
            'उल्टी': 'nausea',
            'सूजन': 'swelling',
            'खून': 'bleeding',
            'दर्द': 'pain',
            'सांस': 'breathing',
            'कोई नहीं': 'none',
            'ठीक': 'none',
            'कोई समस्या नहीं': 'none'
        },
        'en': {
            'headache': 'headache',
            'head pain': 'headache',
            'nausea': 'nausea',
            'vomiting': 'nausea',
            'swelling': 'swelling',
            'bleeding': 'bleeding',
            'blood': 'bleeding',
            'pain': 'pain',
            'breathing': 'breathing',
            'breath': 'breathing',
            'nothing': 'none',
            'fine': 'none',
            'no problem': 'none'
        }
    };
    
    const currentSymptoms = symptoms[currentLanguage] || symptoms['en'];
    const lowerTranscript = transcript.toLowerCase();
    
    // Find matching symptoms
    const matchedSymptoms = [];
    for (const [keyword, symptom] of Object.entries(currentSymptoms)) {
        if (lowerTranscript.includes(keyword)) {
            matchedSymptoms.push(symptom);
        }
    }
    
    // Update symptom checkboxes
    if (matchedSymptoms.length > 0) {
        matchedSymptoms.forEach(symptom => {
            const checkbox = document.getElementById(symptom);
            if (checkbox) {
                checkbox.checked = true;
                
                // Handle "no symptoms" logic
                if (symptom === 'none') {
                    document.querySelectorAll('input[name="symptoms"]:not(#no-symptoms)').forEach(cb => {
                        cb.checked = false;
                    });
                } else {
                    const noSymptomsCheckbox = document.getElementById('no-symptoms');
                    if (noSymptomsCheckbox) {
                        noSymptomsCheckbox.checked = false;
                    }
                }
            }
        });
        
        const confirmMessage = currentLanguage === 'hi'
            ? 'लक्षण दर्ज किए गए'
            : 'Symptoms recorded';
        
        speak(confirmMessage);
        showToast(confirmMessage, 'success', 2000);
    }
}

function processGeneralVoiceCommand(transcript) {
    const lowerTranscript = transcript.toLowerCase();
    
    // Common voice commands
    if (lowerTranscript.includes('help') || lowerTranscript.includes('मदद')) {
        showHelp();
    } else if (lowerTranscript.includes('next') || lowerTranscript.includes('आगे')) {
        const nextBtn = document.getElementById('nextBtn');
        if (nextBtn) nextBtn.click();
    } else if (lowerTranscript.includes('back') || lowerTranscript.includes('पीछे')) {
        const prevBtn = document.getElementById('prevBtn');
        if (prevBtn) prevBtn.click();
    } else if (lowerTranscript.includes('emergency') || lowerTranscript.includes('आपातकाल')) {
        showEmergencyModal();
    } else {
        // Command not recognized
        speak(currentLanguage === 'hi' 
            ? 'समझ नहीं आया। मदद के लिए "मदद" कहें।'
            : 'Command not understood. Say "help" for assistance.');
    }
}

// ============================================
// SPEECH SYNTHESIS
// ============================================

function setupSpeechSynthesis() {
    if ('speechSynthesis' in window) {
        speechSynthesis = window.speechSynthesis;
        
        // Load available voices
        loadVoices();
        
        // Handle voice changes
        speechSynthesis.onvoiceschanged = loadVoices;
    }
}

function loadVoices() {
    const voices = speechSynthesis.getVoices();
    console.log('Available voices:', voices.length);
    
    // Find best voice for current language
    const preferredVoice = findBestVoice(voices, voiceLanguage);
    if (preferredVoice) {
        console.log('Selected voice:', preferredVoice.name, preferredVoice.lang);
    }
}

function findBestVoice(voices, language) {
    // Try to find exact match
    let voice = voices.find(v => v.lang === language);
    if (voice) return voice;
    
    // Try to find language match (e.g., 'hi' matches 'hi-IN')
    const langCode = language.split('-')[0];
    voice = voices.find(v => v.lang.startsWith(langCode));
    if (voice) return voice;
    
    // Fallback to default voice
    return voices.find(v => v.default) || voices[0];
}

function speak(text, onEnd = null) {
    if (!voiceSupported || !speechSynthesis || !text) return;
    
    // Stop any current speech
    speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(text);
    const settings = VOICE_SETTINGS[currentLanguage] || VOICE_SETTINGS['en'];
    
    utterance.lang = settings.lang;
    utterance.rate = settings.rate;
    utterance.pitch = settings.pitch;
    utterance.volume = settings.volume;
    
    // Find best voice
    const voices = speechSynthesis.getVoices();
    const voice = findBestVoice(voices, settings.lang);
    if (voice) {
        utterance.voice = voice;
    }
    
    utterance.onstart = () => {
        isSpeaking = true;
        updateSpeechButton(true);
    };
    
    utterance.onend = () => {
        isSpeaking = false;
        updateSpeechButton(false);
        if (onEnd) onEnd();
    };
    
    utterance.onerror = (error) => {
        console.error('Speech synthesis error:', error);
        isSpeaking = false;
        updateSpeechButton(false);
    };
    
    currentUtterance = utterance;
    speechSynthesis.speak(utterance);
    
    // Track speech usage
    trackEvent('text_to_speech', 'Voice', text.length);
}

function stopSpeaking() {
    if (speechSynthesis && isSpeaking) {
        speechSynthesis.cancel();
    }
}

// ============================================
// VOICE UI COMPONENTS
// ============================================

function setupVoiceButtons() {
    // Setup main voice assistant button
    const voiceButton = document.getElementById('voiceButton');
    if (voiceButton) {
        voiceButton.addEventListener('click', toggleVoiceAssistant);
    }
    
    // Setup individual voice input buttons
    const voiceInputButtons = document.querySelectorAll('.voice-btn');
    voiceInputButtons.forEach(button => {
        button.addEventListener('click', function() {
            const inputGroup = this.closest('.voice-input-group');
            const input = inputGroup ? inputGroup.querySelector('input, select') : null;
            
            if (input) {
                const inputType = input.type === 'number' ? 'number' : 
                                input.tagName.toLowerCase() === 'select' ? 'select' : 'text';
                startVoiceInput(input.id, inputType);
            }
        });
    });
}

function toggleVoiceAssistant() {
    if (isListening) {
        stopVoiceRecognition();
    } else {
        startGeneralVoiceRecognition();
    }
}

function startVoiceInput(fieldId, fieldType = 'text') {
    if (!voiceSupported) {
        showToast(
            currentLanguage === 'hi' 
                ? 'आवाज़ का सुविधा उपलब्ध नहीं है'
                : 'Voice input not available',
            'warning'
        );
        return;
    }
    
    // Provide instructions based on field type
    let instruction = '';
    switch (fieldType) {
        case 'number':
            instruction = currentLanguage === 'hi' 
                ? 'संख्या बोलें'
                : 'Say the number';
            break;
        case 'select':
            instruction = currentLanguage === 'hi' 
                ? 'विकल्प बोलें'
                : 'Say the option';
            break;
        case 'symptoms':
            instruction = currentLanguage === 'hi' 
                ? 'अपने लक्षण बताएं'
                : 'Tell your symptoms';
            break;
        default:
            instruction = currentLanguage === 'hi' 
                ? 'बोलें'
                : 'Speak now';
    }
    
    speak(instruction, () => {
        setTimeout(() => {
            startVoiceRecognition(fieldId);
        }, 500);
    });
}

function startGeneralVoiceRecognition() {
    const instruction = currentLanguage === 'hi'
        ? 'मैं सुन रहा हूँ। आप क्या चाहते हैं?'
        : 'I\'m listening. What would you like to do?';
    
    speak(instruction, () => {
        setTimeout(() => {
            startVoiceRecognition();
        }, 500);
    });
}

function showVoiceFeedback() {
    const voiceFeedback = document.getElementById('voiceFeedback');
    if (voiceFeedback) {
        voiceFeedback.classList.remove('d-none');
    }
}

function hideVoiceFeedback() {
    const voiceFeedback = document.getElementById('voiceFeedback');
    if (voiceFeedback) {
        voiceFeedback.classList.add('d-none');
    }
}

function updateVoiceButton(listening) {
    const voiceIcon = document.getElementById('voiceIcon');
    const voiceButton = document.getElementById('voiceButton');
    
    if (voiceIcon) {
        if (listening) {
            voiceIcon.className = 'fas fa-stop';
            voiceButton.classList.add('btn-danger');
            voiceButton.classList.remove('btn-success');
        } else {
            voiceIcon.className = 'fas fa-microphone';
            voiceButton.classList.add('btn-success');
            voiceButton.classList.remove('btn-danger');
        }
    }
}

function updateSpeechButton(speaking) {
    // Update any speech-related UI elements
    const speechButtons = document.querySelectorAll('.speech-btn');
    speechButtons.forEach(button => {
        if (speaking) {
            button.classList.add('btn-warning');
            button.disabled = true;
        } else {
            button.classList.remove('btn-warning');
            button.disabled = false;
        }
    });
}

function disableVoiceFeatures() {
    // Hide or disable voice-related elements
    const voiceElements = document.querySelectorAll('.voice-btn, #voiceButton, .voice-feature');
    voiceElements.forEach(element => {
        element.style.display = 'none';
    });
    
    // Show voice not supported message
    const voiceNotSupported = document.querySelectorAll('.voice-not-supported');
    voiceNotSupported.forEach(element => {
        element.style.display = 'block';
    });
}

// ============================================
// VOICE LANGUAGE MANAGEMENT
// ============================================

function updateVoiceLanguage() {
    const settings = VOICE_SETTINGS[currentLanguage] || VOICE_SETTINGS['en'];
    voiceLanguage = settings.lang;
    
    if (speechRecognition) {
        speechRecognition.lang = voiceLanguage;
    }
    
    console.log('Voice language updated to:', voiceLanguage);
}

// ============================================
// VOICE ACCESSIBILITY
// ============================================

function provideVoiceHelp() {
    const helpText = currentLanguage === 'hi' ? `
        आपको आवाज़ से मदद मिल सकती है। 
        संख्या भरने के लिए संख्या बोलें। 
        विकल्प चुनने के लिए विकल्प का नाम बोलें। 
        आगे बढ़ने के लिए "आगे" कहें। 
        पीछे जाने के लिए "पीछे" कहें। 
        आपातकाल के लिए "आपातकाल" कहें।
    ` : `
        You can get voice assistance. 
        Say numbers to fill number fields. 
        Say option names to select options. 
        Say "next" to go forward. 
        Say "back" to go backward. 
        Say "emergency" for emergency help.
    `;
    
    speak(helpText.trim());
}

// ============================================
// INITIALIZATION
// ============================================

// Initialize voice when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Small delay to ensure other scripts are loaded
    setTimeout(initializeVoice, 1000);
});

// Update voice language when main language changes
window.addEventListener('languagechange', updateVoiceLanguage);

console.log('🎤 MataGuard AI Voice Interface - Loaded');
