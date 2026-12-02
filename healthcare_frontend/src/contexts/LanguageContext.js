import React, { createContext, useContext, useState } from "react";

const translations = {
    en: {
        language: "Language",
        english: "English", hindi: "Hindi", kannada: "Kannada", tamil: "Tamil", telugu: "Telugu",
        navCare: "Care", navHealthAwareness: "Health Awareness", navAppointments: "Appointments", navProfile: "Profile", navDataset: "Dataset", navInsights: "Model insights",
        saveProfile: "Save profile", preferredLanguage: "Preferred language", phone: "Phone number", whatsappConsent: "I agree to receive appointment reminders on WhatsApp.",
        appointmentDetails: "Appointment details", backAppointments: "Back to appointments", status: "Status", dateTime: "Date and time", duration: "Duration", reasonVisit: "Reason for visit", approve: "Approve appointment", reject: "Reject request", loadingAppointment: "Loading appointment…",
        careSpace: "Your care space",
        careCloser: "Care, closer to home.",
        welcome: "Welcome",
        findClinician: "Find a clinician",
        findQuestion: "Who would you like to speak with?",
        specialization: "Specialization",
        languagePlaceholder: "Language",
        search: "Search",
        availableTimes: "View available times",
        availableAppointments: "Available appointments",
        chooseTime: "Choose a time with",
        bookSlot: "Book this slot",
        noSlots: "No open slots in the next two weeks.",
        upcomingCare: "Upcoming care",
        appointments: "Your appointments",
        noAppointments: "No appointments yet.",
        cancel: "Cancel",
        profile: "Profile",
        myAppointments: "My appointments",
        records: "Your records",
        history: "History & prescriptions",
        notifications: "Notifications",
        stayLoop: "Stay in the loop",
        noNotifications: "No new notifications.",
        loading: "Loading your care space...",
        notFound: "No clinicians match those filters yet.",
        bookingSuccess: "Your appointment request is booked and waiting for confirmation.",
        bookingError: "That slot is no longer available.",
        heroEyebrow: "Human care, intelligently connected",
        heroTitleOne: "Care that",
        heroTitleTwo: "feels closer.",
        heroDescription: "A more considered way to move through healthcare. Thoughtful access, trusted people and space to feel looked after.",
        begin: "Begin your care journey",
        signUp: "Sign up", signIn: "Sign in",
        openCare: "Open your care space",
        approach: "The careline approach",
        approachTitle: "Healthcare can be",
        approachTitleAccent: "more human.",
        approachNote: "We create room for the part of care that technology often forgets: clarity, continuity and the feeling that someone is truly with you.",
        designed: "Designed around you",
        calmerPath: "A calmer path",
        forward: "forward.",
        services: [
            ["A clearer way to care", "One calm place for appointments, conversations and the care that follows."],
            ["Care that meets you", "Move from a first question to a trusted clinician without losing your context."],
            ["Always within reach", "Your care team, your timeline, your next best step, thoughtfully connected."],
        ],
        closingKicker: "A better feeling is possible",
        closingTitle: "Start with",
        closingAccent: "one small step.",
        closingButton: "Meet your careline",
        backTop: "Back to top",
        contact: "Contact",
        scrollExplore: "Scroll to explore",
        telemedicine: {
            eyebrow: "Care concierge", hero: "What do you need help with?", intro: "Tell us what you are looking for and we will help you find the right healthcare professional.", start: "Start here", addDetails: "Add your details", begin: "Begin simply", choose: "Choose what feels closest.", chooseNote: "You do not need to know a medical specialty. Start with the concern and we will explain the match.",
            concern: "Select concern", lookingFor: "Looking for a", matching: "Explainable matching", professionals: "Healthcare professionals who may help", chooseConcern: "Choose a concern above to prioritize the most relevant specialty.", suggested: "Suggested specialization", refine: "Refine by language, affordability or availability.", anyLanguage: "Any language", anyPrice: "Any price", hasAvailability: "Has availability", onlineNow: "Online now", offline: "Offline", finding: "Finding a good match...", noMatches: "No professionals match these filters. Try another concern, language or price range.",
            book: "Book consultation", chooseDoctorTime: "Choose a time with", bookingNote: "This is the configured availability for this doctor. Booking creates a real appointment in the backend.", bookThis: "Book this consultation", noAvailable: "No available slots are configured for this doctor.", configuredFee: "configured consultation fee", nextAvailable: "Next available", years: "years", careTimeline: "Your care timeline", recordsTitle: "Appointments and records", noAppointments: "No appointments yet.", history: "History & prescriptions", completed: "Consultation completed", prescription: "Prescription", notifications: "Notifications", noNotifications: "No new notifications.", back: "Back to careline",
            concerns: [["general", "General Health", "General Physician"], ["fever", "Fever / Cold", "General Physician"], ["child", "Child Health", "Pediatrician"], ["women", "Women's Health", "Gynecologist"], ["mental", "Mental Health", "Mental Health Counselor"], ["skin", "Skin Problems", "Dermatologist"], ["eye", "Eye Problems", "Ophthalmologist"], ["chronic", "Chronic Conditions", "General Physician"], ["other", "Other", "General Physician"]],
        },
    },
    hi: {
        language: "भाषा",
        english: "अंग्रेज़ी", hindi: "हिन्दी", kannada: "ಕನ್ನಡ", tamil: "தமிழ்", telugu: "తెలుగు",
        navCare: "देखभाल", navHealthAwareness: "स्वास्थ्य जागरूकता", navAppointments: "अपॉइंटमेंट", navProfile: "प्रोफ़ाइल", navDataset: "डेटासेट", navInsights: "मॉडल विश्लेषण",
        saveProfile: "प्रोफ़ाइल सहेजें", preferredLanguage: "पसंदीदा भाषा", phone: "फ़ोन नंबर", whatsappConsent: "मैं WhatsApp पर अपॉइंटमेंट रिमाइंडर पाने के लिए सहमत हूँ।",
        appointmentDetails: "अपॉइंटमेंट का विवरण", backAppointments: "अपॉइंटमेंट पर वापस जाएं", status: "स्थिति", dateTime: "तारीख और समय", duration: "अवधि", reasonVisit: "मिलने का कारण", approve: "अपॉइंटमेंट स्वीकार करें", reject: "अनुरोध अस्वीकार करें", loadingAppointment: "अपॉइंटमेंट लोड हो रहा है…",
        careSpace: "आपकी देखभाल की जगह",
        careCloser: "देखभाल, आपके घर के करीब।",
        welcome: "स्वागत है",
        findClinician: "डॉक्टर खोजें",
        findQuestion: "आप किससे बात करना चाहेंगे?",
        specialization: "विशेषज्ञता",
        languagePlaceholder: "भाषा",
        search: "खोजें",
        availableTimes: "समय देखें",
        availableAppointments: "उपलब्ध अपॉइंटमेंट",
        chooseTime: "समय चुनें",
        bookSlot: "यह समय बुक करें",
        noSlots: "अगले दो हफ्तों में कोई समय उपलब्ध नहीं है।",
        upcomingCare: "आने वाली देखभाल",
        appointments: "आपके अपॉइंटमेंट",
        noAppointments: "अभी कोई अपॉइंटमेंट नहीं है।",
        cancel: "रद्द करें",
        profile: "प्रोफ़ाइल",
        myAppointments: "मेरे अपॉइंटमेंट",
        records: "आपके रिकॉर्ड",
        history: "इतिहास और प्रिस्क्रिप्शन",
        notifications: "सूचनाएं",
        stayLoop: "जानकारी पाते रहें",
        noNotifications: "कोई नई सूचना नहीं है।",
        loading: "आपकी देखभाल की जगह लोड हो रही है...",
        notFound: "इन फ़िल्टर के अनुसार कोई डॉक्टर नहीं मिला।",
        bookingSuccess: "आपका अपॉइंटमेंट बुक हो गया है और पुष्टि की प्रतीक्षा में है।",
        bookingError: "यह समय अब उपलब्ध नहीं है।",
        heroEyebrow: "इंसानी देखभाल, समझदारी से जुड़ी हुई",
        heroTitleOne: "देखभाल जो",
        heroTitleTwo: "करीब महसूस हो।",
        heroDescription: "स्वास्थ्य सेवा का एक सरल और संवेदनशील तरीका। भरोसेमंद लोगों तक पहुंच और अपने लिए जगह।",
        begin: "अपनी देखभाल शुरू करें",
        signUp: "साइन अप", signIn: "साइन इन",
        openCare: "अपनी देखभाल खोलें",
        approach: "केयरलाइन का तरीका",
        approachTitle: "स्वास्थ्य सेवा",
        approachTitleAccent: "और मानवीय हो सकती है।",
        approachNote: "हम देखभाल के उस हिस्से के लिए जगह बनाते हैं जिसे तकनीक अक्सर भूल जाती है: स्पष्टता, निरंतरता और यह एहसास कि कोई आपके साथ है।",
        designed: "आपके लिए बनाया गया",
        calmerPath: "आगे बढ़ने का",
        forward: "शांत रास्ता।",
        services: [
            ["देखभाल का सरल तरीका", "अपॉइंटमेंट, बातचीत और आगे की देखभाल के लिए एक शांत जगह।"],
            ["देखभाल जो आप तक पहुंचे", "पहले सवाल से भरोसेमंद डॉक्टर तक, बिना आपकी जानकारी खोए।"],
            ["हमेशा आपके पास", "आपकी देखभाल टीम, आपकी समयरेखा और आपका अगला कदम, साथ जुड़े हुए।"],
        ],
        closingKicker: "बेहतर महसूस करना संभव है",
        closingTitle: "एक",
        closingAccent: "छोटे कदम से शुरू करें।",
        closingButton: "केयरलाइन से मिलें",
        backTop: "ऊपर जाएं",
        contact: "संपर्क",
        scrollExplore: "देखने के लिए स्क्रॉल करें",
        telemedicine: {
            eyebrow: "देखभाल सहायक", hero: "आपको किस मदद की ज़रूरत है?", intro: "बताएं कि आप क्या खोज रहे हैं और हम सही स्वास्थ्य विशेषज्ञ तक पहुंचने में आपकी मदद करेंगे।", start: "यहां से शुरू करें", addDetails: "अपनी जानकारी जोड़ें", begin: "सरल शुरुआत", choose: "जो सबसे करीब लगे उसे चुनें।", chooseNote: "आपको मेडिकल विशेषज्ञता जानने की जरूरत नहीं है। चिंता चुनें और हम मिलान समझाएंगे।", concern: "चिंता चुनें", lookingFor: "खोज रहे हैं", matching: "समझने योग्य मिलान", professionals: "आपकी मदद कर सकने वाले स्वास्थ्य विशेषज्ञ", chooseConcern: "सबसे सही विशेषज्ञता पाने के लिए ऊपर से चिंता चुनें।", suggested: "सुझाई गई विशेषज्ञता", refine: "भाषा, कीमत या उपलब्धता से परिणाम बदलें।", anyLanguage: "कोई भी भाषा", anyPrice: "कोई भी कीमत", hasAvailability: "उपलब्ध समय", onlineNow: "अभी ऑनलाइन", offline: "ऑफलाइन", finding: "सही मिलान खोज रहे हैं...", noMatches: "इन फ़िल्टर से कोई विशेषज्ञ नहीं मिला। दूसरी चिंता, भाषा या कीमत आज़माएं।", book: "अपॉइंटमेंट बुक करें", chooseDoctorTime: "समय चुनें", bookingNote: "यह डॉक्टर द्वारा दी गई उपलब्धता है। बुकिंग बैकएंड में वास्तविक अपॉइंटमेंट बनाएगी।", bookThis: "यह अपॉइंटमेंट बुक करें", noAvailable: "इस डॉक्टर के लिए कोई समय उपलब्ध नहीं है।", configuredFee: "निर्धारित परामर्श शुल्क", nextAvailable: "अगला समय", years: "वर्ष", careTimeline: "आपकी देखभाल की समयरेखा", recordsTitle: "अपॉइंटमेंट और रिकॉर्ड", noAppointments: "अभी कोई अपॉइंटमेंट नहीं है।", history: "इतिहास और प्रिस्क्रिप्शन", completed: "परामर्श पूरा हुआ", prescription: "प्रिस्क्रिप्शन", notifications: "सूचनाएं", noNotifications: "कोई नई सूचना नहीं है।", back: "केयरलाइन पर वापस",
            concerns: [["general", "सामान्य स्वास्थ्य", "जनरल फिजिशियन"], ["fever", "बुखार / सर्दी", "जनरल फिजिशियन"], ["child", "बच्चों का स्वास्थ्य", "बाल रोग विशेषज्ञ"], ["women", "महिलाओं का स्वास्थ्य", "स्त्री रोग विशेषज्ञ"], ["mental", "मानसिक स्वास्थ्य", "मानसिक स्वास्थ्य सलाहकार"], ["skin", "त्वचा की समस्या", "त्वचा विशेषज्ञ"], ["eye", "आंखों की समस्या", "नेत्र विशेषज्ञ"], ["chronic", "पुरानी बीमारी", "जनरल फिजिशियन"], ["other", "अन्य", "जनरल फिजिशियन"]],
        },
    },
    kn: {
        language: "ಭಾಷೆ", english: "ಇಂಗ್ಲಿಷ್", hindi: "ಹಿಂದಿ", kannada: "ಕನ್ನಡ", tamil: "ತಮಿಳು", telugu: "ತೆಲುಗು",
        navCare: "ಆರೈಕೆ", navHealthAwareness: "ಆರೋಗ್ಯ ಜಾಗೃತಿ", navAppointments: "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳು", navProfile: "ಪ್ರೊಫೈಲ್", navDataset: "ಡೇಟಾಸೆಟ್", navInsights: "ಮಾದರಿ ಒಳನೋಟಗಳು",
        saveProfile: "ಪ್ರೊಫೈಲ್ ಉಳಿಸಿ", preferredLanguage: "ಆದ್ಯತೆಯ ಭಾಷೆ", phone: "ಫೋನ್ ಸಂಖ್ಯೆ", whatsappConsent: "WhatsApp ನಲ್ಲಿ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ನೆನಪಿನ ಸಂದೇಶಗಳನ್ನು ಸ್ವೀಕರಿಸಲು ನಾನು ಒಪ್ಪುತ್ತೇನೆ.",
        appointmentDetails: "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ವಿವರಗಳು", backAppointments: "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳಿಗೆ ಹಿಂತಿರುಗಿ", status: "ಸ್ಥಿತಿ", dateTime: "ದಿನಾಂಕ ಮತ್ತು ಸಮಯ", duration: "ಅವಧಿ", reasonVisit: "ಭೇಟಿಯ ಕಾರಣ", approve: "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಅನುಮೋದಿಸಿ", reject: "ವಿನಂತಿಯನ್ನು ತಿರಸ್ಕರಿಸಿ", loadingAppointment: "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ…",
        heroEyebrow: "ಮಾನವೀಯ ಆರೈಕೆ, ಬುದ್ಧಿವಂತ ಸಂಪರ್ಕ", heroTitleOne: "ಆರೈಕೆ", heroTitleTwo: "ಮನೆಗೆ ಹತ್ತಿರ.", heroDescription: "ಆರೋಗ್ಯ ಸೇವೆಯನ್ನು ಸರಳವಾಗಿ ಅನುಭವಿಸಲು ಒಂದು ಉತ್ತಮ ಮಾರ್ಗ.", begin: "ನಿಮ್ಮ ಆರೈಕೆ ಪ್ರಯಾಣ ಪ್ರಾರಂಭಿಸಿ", signUp: "ಸೈನ್ ಅಪ್", signIn: "ಲಾಗಿನ್", openCare: "ನಿಮ್ಮ ಆರೈಕೆಯನ್ನು ತೆರೆಯಿರಿ", approach: "ಕೇರ್‌ಲೈನ್ ವಿಧಾನ", designed: "ನಿಮಗಾಗಿ ವಿನ್ಯಾಸಗೊಳಿಸಲಾಗಿದೆ", contact: "ಸಂಪರ್ಕ", scrollExplore: "ಅನ್ವೇಷಿಸಲು ಸ್ಕ್ರೋಲ್ ಮಾಡಿ", careCloser: "ಆರೈಕೆ, ನಿಮ್ಮ ಮನೆಯ ಹತ್ತಿರ.", approachTitle: "ಆರೋಗ್ಯ ಸೇವೆ", approachTitleAccent: "ಇನ್ನಷ್ಟು ಮಾನವೀಯವಾಗಬಹುದು.", approachNote: "ಸ್ಪಷ್ಟತೆ, ನಿರಂತರತೆ ಮತ್ತು ನಿಮ್ಮ ಜೊತೆ ಯಾರೋ ಇದ್ದಾರೆ ಎಂಬ ಭಾವನೆಗೆ ನಾವು ಆದ್ಯತೆ ನೀಡುತ್ತೇವೆ.", calmerPath: "ಶಾಂತವಾದ", forward: "ಮುಂದಿನ ಹೆಜ್ಜೆ.", closingKicker: "ಉತ್ತಮ ಅನುಭವ ಸಾಧ್ಯ", closingTitle: "ಪ್ರಾರಂಭಿಸಿ", closingAccent: "ಒಂದು ಸಣ್ಣ ಹೆಜ್ಜೆಯಿಂದ.", closingButton: "ಕೇರ್‌ಲೈನ್ ಪರಿಚಯ", backTop: "ಮೇಲಕ್ಕೆ",
        services: [["ಸರಳ ಆರೈಕೆ", "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಮತ್ತು ಸಂಭಾಷಣೆಗೆ ಒಂದೇ ಸ್ಥಳ."],["ನಿಮ್ಮ ಬಳಿಗೆ ಬರುವ ಆರೈಕೆ", "ನಿಮ್ಮ ವಿವರಗಳನ್ನು ಕಳೆದುಕೊಳ್ಳದೆ ಸರಿಯಾದ ವೈದ್ಯರನ್ನು ಸಂಪರ್ಕಿಸಿ."],["ಯಾವಾಗಲೂ ಹತ್ತಿರ", "ನಿಮ್ಮ ಆರೈಕೆ ತಂಡ ಮತ್ತು ಮುಂದಿನ ಹೆಜ್ಜೆ ಒಂದೇ ಕಡೆ."]]
    },
    ta: {
        language: "மொழி", english: "ஆங்கிலம்", hindi: "இந்தி", kannada: "கன்னடம்", tamil: "தமிழ்", telugu: "தெலுங்கு",
        navCare: "பராமரிப்பு", navHealthAwareness: "சுகாதார விழிப்புணர்வு", navAppointments: "சந்திப்புகள்", navProfile: "சுயவிவரம்", navDataset: "தரவுத்தொகுப்பு", navInsights: "மாதிரி நுண்ணறிவு",
        saveProfile: "சுயவிவரத்தைச் சேமி", preferredLanguage: "விருப்ப மொழி", phone: "தொலைபேசி எண்", whatsappConsent: "WhatsApp-ல் சந்திப்பு நினைவூட்டல்களைப் பெற ஒப்புக்கொள்கிறேன்.",
        appointmentDetails: "சந்திப்பு விவரங்கள்", backAppointments: "சந்திப்புகளுக்குத் திரும்பு", status: "நிலை", dateTime: "தேதி மற்றும் நேரம்", duration: "கால அளவு", reasonVisit: "சந்திப்பிற்கான காரணம்", approve: "சந்திப்பை ஒப்புதல் அளி", reject: "கோரிக்கையை நிராகரி", loadingAppointment: "சந்திப்பு ஏற்றப்படுகிறது…",
        heroEyebrow: "மனிதநேய பராமரிப்பு, புத்திசாலித்தனமாக இணைக்கப்பட்டது", heroTitleOne: "பராமரிப்பு", heroTitleTwo: "உங்கள் வீட்டருகில்.", heroDescription: "சுகாதார சேவையை எளிதாக அணுகும் புதிய வழி.", begin: "உங்கள் பராமரிப்பு பயணத்தைத் தொடங்குங்கள்", signUp: "பதிவு செய்", signIn: "உள்நுழை", openCare: "உங்கள் பராமரிப்பைத் திறக்கவும்", approach: "கேர்லைன் அணுகுமுறை", designed: "உங்களுக்காக வடிவமைக்கப்பட்டது", contact: "தொடர்பு", scrollExplore: "ஆராய கீழே நகர்த்தவும்", careCloser: "பராமரிப்பு, உங்கள் வீட்டருகில்.", approachTitle: "சுகாதார சேவை", approachTitleAccent: "மேலும் மனிதநேயமாக இருக்கலாம்.", approachNote: "தெளிவு, தொடர்ச்சி மற்றும் உங்களுடன் ஒருவர் இருப்பது போன்ற உணர்வை நாங்கள் முன்னிலைப்படுத்துகிறோம்.", calmerPath: "அமைதியான", forward: "அடுத்த படி.", closingKicker: "சிறந்த அனுபவம் சாத்தியம்", closingTitle: "தொடங்குங்கள்", closingAccent: "ஒரு சிறிய படியுடன்.", closingButton: "கேர்லைனை சந்திக்கவும்", backTop: "மேலே",
        services: [["எளிய பராமரிப்பு", "சந்திப்புகள் மற்றும் உரையாடல்களுக்கு ஒரே இடம்."],["உங்களைச் சந்திக்கும் பராமரிப்பு", "உங்கள் விவரங்களை இழக்காமல் சரியான மருத்துவரை அணுகுங்கள்."],["எப்போதும் அருகில்", "உங்கள் பராமரிப்பு குழுவும் அடுத்த படியும் இணைக்கப்பட்டுள்ளன."]]
    },
    te: {
        language: "భాష", english: "ఆంగ్లం", hindi: "హిందీ", kannada: "కన్నడ", tamil: "తమిళం", telugu: "తెలుగు",
        navCare: "సంరక్షణ", navHealthAwareness: "ఆరోగ్య అవగాహన", navAppointments: "అపాయింట్‌మెంట్‌లు", navProfile: "ప్రొఫైల్", navDataset: "డేటాసెట్", navInsights: "మోడల్ అంతర్దృష్టులు",
        saveProfile: "ప్రొఫైల్‌ను సేవ్ చేయండి", preferredLanguage: "ఇష్టమైన భాష", phone: "ఫోన్ నంబర్", whatsappConsent: "WhatsAppలో అపాయింట్‌మెంట్ రిమైండర్‌లు పొందడానికి నేను అంగీకరిస్తున్నాను.",
        appointmentDetails: "అపాయింట్‌మెంట్ వివరాలు", backAppointments: "అపాయింట్‌మెంట్‌లకు తిరిగి వెళ్లండి", status: "స్థితి", dateTime: "తేదీ మరియు సమయం", duration: "వ్యవధి", reasonVisit: "సందర్శన కారణం", approve: "అపాయింట్‌మెంట్‌ను ఆమోదించండి", reject: "అభ్యర్థనను తిరస్కరించండి", loadingAppointment: "అపాయింట్‌మెంట్ లోడ్ అవుతోంది…",
        heroEyebrow: "మానవీయ సంరక్షణ, తెలివిగా అనుసంధానం", heroTitleOne: "సంరక్షణ", heroTitleTwo: "ఇంటికి దగ్గరగా.", heroDescription: "ఆరోగ్య సేవలను సులభంగా పొందడానికి మరింత మెరుగైన మార్గం.", begin: "మీ సంరక్షణ ప్రయాణాన్ని ప్రారంభించండి", signUp: "సైన్ అప్", signIn: "సైన్ ఇన్", openCare: "మీ సంరక్షణను తెరవండి", approach: "కేర్‌లైన్ విధానం", designed: "మీ కోసం రూపొందించబడింది", contact: "సంప్రదించండి", scrollExplore: "చూడటానికి స్క్రోల్ చేయండి", careCloser: "సంరక్షణ, మీ ఇంటికి దగ్గరగా.", approachTitle: "ఆరోగ్య సేవలు", approachTitleAccent: "మరింత మానవీయంగా ఉండవచ్చు.", approachNote: "స్పష్టత, నిరంతర సంరక్షణ మరియు మీతో ఎవరో ఉన్నారనే భావనకు మేము ప్రాధాన్యత ఇస్తాము.", calmerPath: "ప్రశాంతమైన", forward: "ముందడుగు.", closingKicker: "మంచి అనుభూతి సాధ్యమే", closingTitle: "ప్రారంభించండి", closingAccent: "ఒక చిన్న అడుగుతో.", closingButton: "కేర్‌లైన్‌ను కలవండి", backTop: "పైకి",
        services: [["సులభమైన సంరక్షణ", "అపాయింట్‌మెంట్‌లు, సంభాషణల కోసం ఒకే స్థలం."],["మీకు చేరువైన సంరక్షణ", "మీ వివరాలు కోల్పోకుండా సరైన వైద్యుడిని సంప్రదించండి."],["ఎల్లప్పుడూ అందుబాటులో", "మీ సంరక్షణ బృందం మరియు తదుపరి అడుగు అనుసంధానమై ఉంటాయి."]]
    }
};


// Translate existing hard-coded UI strings by matching them against the
// English entries in the shared dictionary. Unknown text is returned unchanged.
function normalizeUiText(value) {
    return String(value).replace(/\s+/g, " ").trim().toLocaleLowerCase();
}

function findTranslationPath(englishNode, targetNode, sought, path = []) {
    if (typeof englishNode === "string" && normalizeUiText(englishNode) === sought) {
        let targetValue = targetNode;
        for (const part of path) {
            if (targetValue == null) return null;
            targetValue = targetValue[part];
        }
        return typeof targetValue === "string" ? targetValue : null;
    }

    if (Array.isArray(englishNode)) {
        for (let i = 0; i < englishNode.length; i += 1) {
            const found = findTranslationPath(englishNode[i], targetNode, sought, [...path, i]);
            if (found !== null) return found;
        }
        return null;
    }

    if (englishNode && typeof englishNode === "object") {
        for (const key of Object.keys(englishNode)) {
            const found = findTranslationPath(englishNode[key], targetNode, sought, [...path, key]);
            if (found !== null) return found;
        }
    }

    return null;
}

export function translateUiText(text, language = "en") {
    if (typeof text !== "string" || !text.trim()) return text;

    const targetLanguage = translations[language] || translations.en;
    const sought = normalizeUiText(text);
    const translated = findTranslationPath(translations.en, targetLanguage, sought);

    return translated || text;
}

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
    const [language, setLanguage] = useState(() => localStorage.getItem("careline-language") || "en");
    const changeLanguage = (nextLanguage) => {
        setLanguage(nextLanguage);
        localStorage.setItem("careline-language", nextLanguage);
    };
    const selected = translations[language] || translations.en;
    const value = { language, changeLanguage, t: { ...translations.en, ...selected, telemedicine: { ...translations.en.telemedicine, ...(selected.telemedicine || {}) } } };
    return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export const useLanguage = () => useContext(LanguageContext);
