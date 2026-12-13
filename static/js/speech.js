/**
 * Samjho Read-Aloud Controller (Web Speech API)
 * Reliable sentence-chunked TTS with explicit state machine:
 * idle | speaking | paused | completed | error
 */
(function (window) {
  "use strict";

  const LANG_TAGS = {
    en: ["en-IN", "en-GB", "en-US", "en"],
    hi: ["hi-IN", "hi"],
    gu: ["gu-IN", "gu"],
  };

  const UNAVAILABLE_MESSAGES = {
    en: "English speech voice is not available on this browser or device.",
    hi: "इस ब्राउज़र या डिवाइस पर हिन्दी (hi-IN) आवाज़ उपलब्ध नहीं है।",
    gu: "આ બ્રાઉઝર અથવા ઉપકરણ પર ગુજરાતી (gu-IN) અવાજ ઉપલબ્ધ નથી.",
  };

  const STATUS_LABELS = {
    en: {
      ready: "Ready",
      playing: "Playing (EN)",
      paused: "Paused",
      stopped: "Stopped",
      finished: "Finished",
      empty: "No explanation available to read.",
      error: "Could not play speech on this device.",
    },
    hi: {
      ready: "तैयार",
      playing: "चल रहा है (HI)",
      paused: "रोका गया",
      stopped: "बंद किया गया",
      finished: "पूरा हुआ",
      empty: "पढ़ने के लिए कोई स्पष्टीकरण उपलब्ध नहीं है।",
      error: "इस डिवाइस पर आवाज़ नहीं चल सकी।",
    },
    gu: {
      ready: "તૈયાર",
      playing: "ચાલુ છે (GU)",
      paused: "થોભાવ્યું",
      stopped: "બંધ કર્યું",
      finished: "પૂર્ણ થયું",
      empty: "વાંચવા માટે કોઈ સમજૂતી ઉપલબ્ધ નથી.",
      error: "આ ઉપકરણ પર અવાજ ચાલી શક્યો નહીં.",
    },
  };

  class SamjhoSpeech {
    constructor(elements) {
      this.playBtn = elements.playBtn;
      this.pauseBtn = elements.pauseBtn;
      this.resumeBtn = elements.resumeBtn;
      this.stopBtn = elements.stopBtn;
      this.rateSelect = elements.rateSelect;
      this.statusMsg = elements.statusMsg;
      this.waveform = elements.waveform;
      this.langPill = elements.langPill;
      this.getTextAndLang = elements.getTextAndLang;

      this.supported =
        typeof window !== "undefined" &&
        "speechSynthesis" in window &&
        "SpeechSynthesisUtterance" in window;

      this.state = "idle";
      this.voices = [];
      this.chunks = [];
      this.chunkIndex = 0;
      this.activeLang = "en";
      this.activeVoice = null;
      this.utterance = null;
      this._sessionToken = 0;

      this._bindEvents();
      if (this.supported) {
        this._loadVoices();
        if (typeof window.speechSynthesis.addEventListener === "function") {
          window.speechSynthesis.addEventListener("voiceschanged", () => this._loadVoices());
        } else {
          window.speechSynthesis.onvoiceschanged = () => this._loadVoices();
        }
        this._setState("idle", "Ready");
      } else {
        this._setState("error", "Read-aloud is not supported in this browser.");
        this.playBtn.disabled = true;
      }
    }

    _loadVoices() {
      try {
        this.voices = window.speechSynthesis.getVoices() || [];
      } catch (_e) {
        this.voices = [];
      }
    }

    _findVoiceForLanguage(langCode) {
      this._loadVoices();
      const prefs = LANG_TAGS[langCode] || LANG_TAGS.en;
      for (const tag of prefs) {
        const exact = this.voices.find((v) => v.lang && v.lang.toLowerCase() === tag.toLowerCase());
        if (exact) return exact;
      }
      const prefix = langCode.toLowerCase();
      return (
        this.voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(prefix)) || null
      );
    }

    _splitIntoChunks(text, maxLen = 180) {
      const cleaned = (text || "").replace(/\s+/g, " ").trim();
      if (!cleaned) return [];
      const sentences = cleaned.split(/(?<=[.!?।॥])\s+/);
      const chunks = [];
      let current = "";

      for (const sentence of sentences) {
        if (!sentence) continue;
        if (current && current.length + sentence.length + 1 > maxLen) {
          chunks.push(current.trim());
          current = sentence;
        } else {
          current = current ? `${current} ${sentence}` : sentence;
        }
      }
      if (current.trim()) {
        chunks.push(current.trim());
      }
      return chunks.length ? chunks : [cleaned];
    }

    _setState(newState, statusText) {
      this.state = newState;
      if (this.statusMsg && statusText !== undefined) {
        this.statusMsg.textContent = statusText;
      }
      if (this.waveform) {
        this.waveform.classList.toggle("playing", newState === "speaking");
      }

      const isSpeaking = newState === "speaking";
      const isPaused = newState === "paused";
      this.playBtn.disabled = !this.supported || isSpeaking || isPaused;
      this.pauseBtn.disabled = !isSpeaking;
      this.resumeBtn.disabled = !isPaused;
      this.stopBtn.disabled = !(isSpeaking || isPaused);
    }

    _statusLabel(key) {
      const lang = this.activeLang || "en";
      const dict = STATUS_LABELS[lang] || STATUS_LABELS.en;
      return dict[key] || STATUS_LABELS.en[key] || key;
    }

    setLanguageIndicator(langCode) {
      this.activeLang = langCode || "en";
      if (this.langPill) {
        this.langPill.textContent = this.activeLang.toUpperCase();
      }
      if (this.state === "idle") {
        this._setState("idle", this._statusLabel("ready"));
      }
    }

    _bindEvents() {
      this.playBtn.addEventListener("click", () => this.play());
      this.pauseBtn.addEventListener("click", () => this.pause());
      this.resumeBtn.addEventListener("click", () => this.resume());
      this.stopBtn.addEventListener("click", () => this.stop());
      if (this.rateSelect) {
        this.rateSelect.addEventListener("change", () => {
          if (this.state === "speaking") {
            // Apply new speed from current chunk seamlessly
            const resumeIdx = this.chunkIndex;
            this._cancelSynthesisOnly();
            this.chunkIndex = resumeIdx;
            this._speakNextChunk();
          }
        });
      }
    }

    _cancelSynthesisOnly() {
      this._sessionToken += 1;
      this.utterance = null;
      if (this.supported) {
        try {
          window.speechSynthesis.cancel();
        } catch (_e) {
          // Ignore browser cancel quirks
        }
      }
    }

    play() {
      if (!this.supported) return;
      const { text, language } = this.getTextAndLang();
      this.setLanguageIndicator(language);

      if (!text || !text.trim()) {
        this._setState("idle", this._statusLabel("empty"));
        return;
      }

      const voice = this._findVoiceForLanguage(language);
      if (!voice && (language === "hi" || language === "gu")) {
        // Never silently read Hindi or Gujarati with an English voice
        this._cancelSynthesisOnly();
        this._setState("error", UNAVAILABLE_MESSAGES[language]);
        return;
      }

      this._cancelSynthesisOnly();
      this.activeLang = language;
      this.activeVoice = voice;
      this.chunks = this._splitIntoChunks(text);
      this.chunkIndex = 0;
      this._speakNextChunk();
    }

    _speakNextChunk() {
      if (!this.supported) return;
      if (this.chunkIndex >= this.chunks.length) {
        this.utterance = null;
        this._setState("completed", this._statusLabel("finished"));
        return;
      }

      const token = this._sessionToken;
      const chunkText = this.chunks[this.chunkIndex];
      const utterance = new SpeechSynthesisUtterance(chunkText);
      utterance.lang =
        (this.activeVoice && this.activeVoice.lang) ||
        (LANG_TAGS[this.activeLang] && LANG_TAGS[this.activeLang][0]) ||
        "en-IN";
      if (this.activeVoice) {
        utterance.voice = this.activeVoice;
      }
      utterance.rate = parseFloat((this.rateSelect && this.rateSelect.value) || "1") || 1;

      utterance.onstart = () => {
        if (token !== this._sessionToken) return;
        this._setState("speaking", this._statusLabel("playing"));
      };

      utterance.onpause = () => {
        if (token !== this._sessionToken) return;
        this._setState("paused", this._statusLabel("paused"));
      };

      utterance.onresume = () => {
        if (token !== this._sessionToken) return;
        this._setState("speaking", this._statusLabel("playing"));
      };

      utterance.onend = () => {
        if (token !== this._sessionToken) return;
        this.chunkIndex += 1;
        this._speakNextChunk();
      };

      utterance.onerror = (event) => {
        if (token !== this._sessionToken) return;
        const errCode = event && event.error;
        if (errCode === "canceled" || errCode === "interrupted") {
          return;
        }
        this.utterance = null;
        this._setState("error", this._statusLabel("error"));
      };

      this.utterance = utterance;
      window.speechSynthesis.speak(utterance);
    }

    pause() {
      if (!this.supported || this.state !== "speaking") return;
      try {
        window.speechSynthesis.pause();
        this._setState("paused", this._statusLabel("paused"));
      } catch (_e) {
        this._setState("error", this._statusLabel("error"));
      }
    }

    resume() {
      if (!this.supported || this.state !== "paused") return;
      try {
        if (window.speechSynthesis.paused) {
          window.speechSynthesis.resume();
          this._setState("speaking", this._statusLabel("playing"));
        } else {
          // Fallback if browser dropped paused state: continue from current chunk
          this._speakNextChunk();
        }
      } catch (_e) {
        this._speakNextChunk();
      }
    }

    stop() {
      if (!this.supported) return;
      this._cancelSynthesisOnly();
      this.chunks = [];
      this.chunkIndex = 0;
      this._setState("idle", this._statusLabel("stopped"));
    }
  }

  window.SamjhoSpeech = SamjhoSpeech;
})(window);
