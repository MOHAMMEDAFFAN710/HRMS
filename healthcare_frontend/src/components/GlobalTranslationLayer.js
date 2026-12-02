import { useEffect, useRef } from "react";
import { useLanguage } from "../contexts/LanguageContext";

/**
 * Lightweight DOM translation layer for legacy pages.
 * Kept self-contained so it does not require translateUiText from LanguageContext.
 * Add additional exact English -> translated strings to UI_TRANSLATIONS as needed.
 */
const UI_TRANSLATIONS = {
  hi: {
    "Language": "भाषा", "English": "अंग्रेज़ी", "Hindi": "हिन्दी", "Kannada": "कन्नड़", "Tamil": "तमिल", "Telugu": "तेलुगु",
    "Care": "देखभाल", "Health Awareness": "स्वास्थ्य जागरूकता", "Appointments": "अपॉइंटमेंट", "Profile": "प्रोफ़ाइल", "Dataset": "डेटासेट",
    "Save profile": "प्रोफ़ाइल सहेजें", "Preferred language": "पसंदीदा भाषा", "Phone number": "फ़ोन नंबर",
    "Appointment details": "अपॉइंटमेंट विवरण", "Back to appointments": "अपॉइंटमेंट पर वापस जाएँ", "Status": "स्थिति",
    "Date and time": "दिनांक और समय", "Duration": "अवधि", "Reason for visit": "विज़िट का कारण",
    "Approve appointment": "अपॉइंटमेंट स्वीकार करें", "Reject request": "अनुरोध अस्वीकार करें", "Loading": "लोड हो रहा है…",
    "Welcome": "स्वागत है", "Search": "खोजें", "Cancel": "रद्द करें", "Sign in": "साइन इन करें",
    "My appointments": "मेरे अपॉइंटमेंट", "Notifications": "सूचनाएँ", "Contact": "संपर्क करें",
    "Back to top": "ऊपर जाएँ", "No appointments yet.": "अभी कोई अपॉइंटमेंट नहीं है।"
  },
  kn: {
    "Language": "ಭಾಷೆ", "English": "ಇಂಗ್ಲಿಷ್", "Hindi": "ಹಿಂದಿ", "Kannada": "ಕನ್ನಡ", "Tamil": "ತಮಿಳು", "Telugu": "ತೆಲುಗು",
    "Care": "ಆರೈಕೆ", "Health Awareness": "ಆರೋಗ್ಯ ಜಾಗೃತಿ", "Appointments": "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು", "Profile": "ಪ್ರೊಫೈಲ್", "Dataset": "ಡೇಟಾಸೆಟ್",
    "Save profile": "ಪ್ರೊಫೈಲ್ ಉಳಿಸಿ", "Preferred language": "ಆದ್ಯತೆಯ ಭಾಷೆ", "Phone number": "ಫೋನ್ ಸಂಖ್ಯೆ",
    "Appointment details": "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ವಿವರಗಳು", "Back to appointments": "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳಿಗೆ ಹಿಂತಿರುಗಿ", "Status": "ಸ್ಥಿತಿ",
    "Date and time": "ದಿನಾಂಕ ಮತ್ತು ಸಮಯ", "Duration": "ಅವಧಿ", "Reason for visit": "ಭೇಟಿಯ ಕಾರಣ",
    "Approve appointment": "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಅನುಮೋದಿಸಿ", "Reject request": "ವಿನಂತಿ ತಿರಸ್ಕರಿಸಿ", "Welcome": "ಸ್ವಾಗತ",
    "Search": "ಹುಡುಕಿ", "Cancel": "ರದ್ದುಮಾಡಿ", "Sign in": "ಸೈನ್ ಇನ್", "My appointments": "ನನ್ನ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು",
    "Notifications": "ಅಧಿಸೂಚನೆಗಳು", "Contact": "ಸಂಪರ್ಕ", "Back to top": "ಮೇಲಕ್ಕೆ", "No appointments yet.": "ಇನ್ನೂ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳಿಲ್ಲ."
  },
  ta: {
    "Language": "மொழி", "English": "ஆங்கிலம்", "Hindi": "இந்தி", "Kannada": "கன்னடம்", "Tamil": "தமிழ்", "Telugu": "தெலுங்கு",
    "Care": "பராமரிப்பு", "Health Awareness": "சுகாதார விழிப்புணர்வு", "Appointments": "சந்திப்புகள்", "Profile": "சுயவிவரம்", "Dataset": "தரவுத்தொகுப்பு",
    "Save profile": "சுயவிவரத்தைச் சேமி", "Preferred language": "விருப்பமான மொழி", "Phone number": "தொலைபேசி எண்",
    "Appointment details": "சந்திப்பு விவரங்கள்", "Back to appointments": "சந்திப்புகளுக்குத் திரும்பு", "Status": "நிலை",
    "Date and time": "தேதி மற்றும் நேரம்", "Duration": "கால அளவு", "Reason for visit": "வருகைக்கான காரணம்",
    "Welcome": "வரவேற்கிறோம்", "Search": "தேடு", "Cancel": "ரத்து செய்", "Sign in": "உள்நுழைக",
    "My appointments": "எனது சந்திப்புகள்", "Notifications": "அறிவிப்புகள்", "Contact": "தொடர்பு", "Back to top": "மேலே செல்",
    "No appointments yet.": "இதுவரை சந்திப்புகள் இல்லை."
  },
  te: {
    "Language": "భాష", "English": "ఆంగ్లం", "Hindi": "హిందీ", "Kannada": "కన్నడ", "Tamil": "తమిళం", "Telugu": "తెలుగు",
    "Care": "సంరక్షణ", "Health Awareness": "ఆరోగ్య అవగాహన", "Appointments": "అపాయింట్‌మెంట్‌లు", "Profile": "ప్రొఫైల్", "Dataset": "డేటాసెట్",
    "Save profile": "ప్రొఫైల్‌ను సేవ్ చేయండి", "Preferred language": "ఇష్టమైన భాష", "Phone number": "ఫోన్ నంబర్",
    "Appointment details": "అపాయింట్‌మెంట్ వివరాలు", "Back to appointments": "అపాయింట్‌మెంట్‌లకు తిరిగి వెళ్ళండి", "Status": "స్థితి",
    "Date and time": "తేదీ మరియు సమయం", "Duration": "వ్యవధి", "Reason for visit": "సందర్శన కారణం",
    "Welcome": "స్వాగతం", "Search": "వెతకండి", "Cancel": "రద్దు చేయండి", "Sign in": "సైన్ ఇన్",
    "My appointments": "నా అపాయింట్‌మెంట్‌లు", "Notifications": "నోటిఫికేషన్‌లు", "Contact": "సంప్రదించండి", "Back to top": "పైకి వెళ్లండి",
    "No appointments yet.": "ఇంకా అపాయింట్‌మెంట్‌లు లేవు."
  }
};

function normalizeText(text) {
  return String(text).replace(/\\s+/g, " ").trim().toLocaleLowerCase();
}

function translateUiText(text, language) {
  if (typeof text !== "string" || !text.trim() || language === "en") return text;

  const dictionary = UI_TRANSLATIONS[language];
  if (!dictionary) return text;

  // Match the whole visible phrase while tolerating extra whitespace and casing.
  const normalizedText = normalizeText(text);
  const key = Object.keys(dictionary).find(
    (english) => normalizeText(english) === normalizedText
  );

  if (!key) return text;

  // Preserve leading/trailing whitespace from the original text node.
  const leadingWhitespace = text.match(/^\\s*/)?.[0] ?? "";
  const trailingWhitespace = text.match(/\\s*$/)?.[0] ?? "";
  return `${leadingWhitespace}${dictionary[key]}${trailingWhitespace}`;
}

export default function GlobalTranslationLayer() {
  const languageContext = useLanguage();
  const language = languageContext?.language || "en";
  const originalTextRef = useRef(new WeakMap());
  const lastTextRef = useRef(new WeakMap());
  const originalAttributesRef = useRef(new WeakMap());
  const lastAttributesRef = useRef(new WeakMap());

  useEffect(() => {
    if (typeof document === "undefined") return undefined;

    const originalText = originalTextRef.current;
    const lastText = lastTextRef.current;
    const originalAttributes = originalAttributesRef.current;
    const lastAttributes = lastAttributesRef.current;
    let observer;
    let scheduled = false;

    const translateTextNode = (node) => {
      const parent = node.parentElement;
      if (parent && parent.closest("script, style, textarea, input, select, option, [contenteditable='true']")) return;
      const current = node.nodeValue;
      if (!current || !current.trim()) return;
      let original = originalText.get(node);
      if (original === undefined || current !== lastText.get(node)) {
        original = current;
        originalText.set(node, original);
      }
      const translated = translateUiText(original, language);
      if (translated !== current) node.nodeValue = translated;
      lastText.set(node, translated);
    };

    const translateElementAttributes = (element) => {
      const attrs = ["placeholder", "title", "aria-label", "alt"];
      let originals = originalAttributes.get(element);
      let lasts = lastAttributes.get(element);
      if (!originals) { originals = {}; originalAttributes.set(element, originals); }
      if (!lasts) { lasts = {}; lastAttributes.set(element, lasts); }
      attrs.forEach((attr) => {
        if (!element.hasAttribute(attr)) return;
        const current = element.getAttribute(attr);
        if (originals[attr] === undefined || current !== lasts[attr]) originals[attr] = current;
        const translated = translateUiText(originals[attr], language);
        if (translated !== current) element.setAttribute(attr, translated);
        lasts[attr] = translated;
      });
    };

    const walk = (root) => {
      if (!root) return;
      if (root.nodeType === Node.TEXT_NODE) {
        translateTextNode(root);
        return;
      }
      if (root.nodeType === Node.ELEMENT_NODE) translateElementAttributes(root);
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) translateTextNode(node);
      if (root.querySelectorAll) root.querySelectorAll("*").forEach(translateElementAttributes);
    };

    const run = () => {
      scheduled = false;
      if (observer) observer.disconnect();
      walk(document.body);
      if (observer) observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["placeholder", "title", "aria-label", "alt"] });
    };

    run();
    observer = new MutationObserver(() => {
      if (scheduled) return;
      scheduled = true;
      Promise.resolve().then(run);
    });
    observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["placeholder", "title", "aria-label", "alt"] });
    return () => observer?.disconnect();
  }, [language]);

  return null;
}
