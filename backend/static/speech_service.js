/**
 * speech_service.js
 *
 * Centralised Speech module for the AI Tutor voice interface.
 * Contains:
 *   - Text-to-Speech (TTS) via Web Speech Synthesis API
 *   - Speech-to-Text (STT) via Web Speech Recognition API
 *   - Transcript capture and forwarding to the backend
 *   - Audio state helpers (isListening flag, voice preloading)
 *
 * This module expects the following DOM elements to exist on the page
 * before it is initialised:
 *   - #mascot          — animated mascot element
 *   - #mainMicBtn      — microphone trigger button
 *   - #statusText      — status label shown to the learner
 *   - #stopAudioBtn    — button that cancels TTS mid-utterance
 *
 * Usage:
 *   Call SpeechService.init() once the DOM is ready.
 */

const SpeechService = (() => {

  // ── DOM references (resolved at init time) ──────────────────────────────
  let mascot, mainMicBtn, statusText, stopAudioBtn;

  // ── TTS state ───────────────────────────────────────────────────────────
  const synth = window.speechSynthesis;

  /**
   * Strip HTML tags and markdown symbols from text, then speak it.
   * Automatically selects a Hindi voice when available; falls back to
   * whatever the browser provides.
   *
   * @param {string} text - Raw text returned by the backend.
   */
  function speakText(text) {
    if (synth.speaking) synth.cancel();

    if (!text) return;

    const cleanText = text.replace(/<[^>]+>/g, '').replace(/[\*\_]/g, '');
    const utterance = new SpeechSynthesisUtterance(cleanText);

    // Auto-select a Hindi voice
    const voices = synth.getVoices();
    let hiVoice = voices.find(v => v.name.includes('Google') && v.lang.includes('hi'));
    if (!hiVoice) hiVoice = voices.find(v => v.lang.includes('hi'));
    if (hiVoice) utterance.voice = hiVoice;

    utterance.rate = 1.0;

    utterance.onstart = () => {
      mascot.classList.add('speaking');
      stopAudioBtn.style.display = 'block';
      statusText.textContent = 'AI is speaking...';
      mainMicBtn.disabled = true;
      mainMicBtn.style.opacity = '0.5';
    };

    utterance.onend = () => {
      mascot.classList.remove('speaking');
      stopAudioBtn.style.display = 'none';
      statusText.textContent = 'Your turn! Tap the mic to reply.';
      mainMicBtn.disabled = false;
      mainMicBtn.style.opacity = '1';
    };

    utterance.onerror = () => {
      mascot.classList.remove('speaking');
      stopAudioBtn.style.display = 'none';
      mainMicBtn.disabled = false;
      mainMicBtn.style.opacity = '1';
    };

    synth.speak(utterance);
  }

  /**
   * Stop any ongoing TTS utterance and reset UI state.
   */
  function stopSpeaking() {
    if (synth.speaking) {
      synth.cancel();
      mascot.classList.remove('speaking');
      stopAudioBtn.style.display = 'none';
      statusText.textContent = 'Stopped. Tap the mic to speak.';
      mainMicBtn.disabled = false;
      mainMicBtn.style.opacity = '1';
    }
  }

  // Preload voices as soon as they are available in the browser
  if (speechSynthesis.onvoiceschanged !== undefined) {
    speechSynthesis.onvoiceschanged = () => synth.getVoices();
  }

  // ── STT state ────────────────────────────────────────────────────────────
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let isListening = false; // Guard flag — prevents InvalidStateError on double-click

  if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.lang = 'hi-IN'; // Listen in Hindi/Hinglish
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
  }

  // ── Backend communication ────────────────────────────────────────────────

  /**
   * Send the recognised transcript to the /chat endpoint and speak the reply.
   *
   * @param {string} message  - Transcript text captured by STT.
   * @param {string} topic    - Current session topic (default: "learning_session").
   */
  async function sendToBackend(message, topic = 'learning_session') {
    statusText.textContent = 'Thinking...';
    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic, message }),
      });

      if (!res.ok) throw new Error('Backend request failed.');
      const data = await res.json();

      console.log('🤖 AI Response:', data.response);
      speakText(data.response);
    } catch (err) {
      console.error(err);
      statusText.textContent = 'Error connecting to AI. Please try again.';
    }
  }

  // ── STT event wiring ─────────────────────────────────────────────────────

  function _wireRecognitionEvents(topic) {
    if (!recognition) return;

    recognition.onstart = () => {
      isListening = true;
      mainMicBtn.classList.add('listening');
      statusText.textContent = 'Listening...';
    };

    recognition.onspeechend = () => {
      recognition.stop();
      mainMicBtn.classList.remove('listening');
    };

    // onend fires after every stop/error — reliable place to reset the flag
    recognition.onend = () => {
      isListening = false;
      mainMicBtn.classList.remove('listening');
    };

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      sendToBackend(transcript, topic);
    };

    recognition.onerror = (event) => {
      console.error('Speech recognition error', event.error);
      isListening = false;
      mainMicBtn.classList.remove('listening');

      if (event.error === 'network') {
        // Network error often means the Hindi STT service is unavailable.
        // Retry once with English so the session isn't completely broken.
        statusText.textContent = 'Network issue — retrying in English...';
        recognition.lang = 'en-US';
        setTimeout(() => {
          if (!isListening) {
            try { recognition.start(); } catch (e) { /* ignore */ }
          }
        }, 800);
      } else if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        statusText.textContent = 'Mic access denied. Please allow microphone.';
      } else {
        statusText.textContent = 'Mic error. Tap to try again.';
      }
    };
  }

  // ── Mic button handler ───────────────────────────────────────────────────

  function _wireMicButton(topic) {
    mainMicBtn.addEventListener('click', () => {
      if (isListening) return; // Already listening — ignore double-click
      if (synth.speaking) synth.cancel(); // Stop AI if user interrupts
      recognition.lang = 'hi-IN'; // Reset to preferred language each time
      try {
        recognition.start();
      } catch (e) {
        console.warn('recognition.start() failed:', e);
      }
    });
  }

  // ── Public API ───────────────────────────────────────────────────────────

  /**
   * Initialise the SpeechService.
   * Must be called once the DOM is fully loaded.
   *
   * @param {object} options
   * @param {string} [options.topic="learning_session"] - Backend topic identifier.
   */
  function init({ topic = 'learning_session' } = {}) {
    // Resolve DOM references
    mascot       = document.getElementById('mascot');
    mainMicBtn   = document.getElementById('mainMicBtn');
    statusText   = document.getElementById('statusText');
    stopAudioBtn = document.getElementById('stopAudioBtn');

    // Wire stop-audio button
    stopAudioBtn.addEventListener('click', stopSpeaking);

    if (recognition) {
      _wireRecognitionEvents(topic);
      _wireMicButton(topic);
    } else {
      statusText.textContent = 'Speech API not supported in your browser.';
      mainMicBtn.style.display = 'none';
    }
  }

  return { init, speakText, stopSpeaking };

})();
