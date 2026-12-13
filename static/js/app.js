/**
 * Samjho — Understand Before You Sign
 * Frontend application controller with safe DOM rendering, theme & font controls,
 * dynamic suggested questions, deadline highlighting, and reliable state management.
 */
(function () {
  "use strict";

  const FONT_SCALES = [90, 100, 110, 120, 130, 140];
  const STORAGE_THEME_KEY = "samjho_theme";
  const STORAGE_FONT_KEY = "samjho_font_scale";

  const UI_STRINGS = {
    en: {
      nav_how: "How it works",
      nav_privacy: "Privacy",
      nav_compare: "Compare versions",
      nav_start: "Get started",
      hero_badge: "Complex documents. Simple understanding.",
      hero_headline_pre: "Important documents.",
      hero_headline_mid: "Made",
      hero_headline_accent: "human",
      hero_subtitle: "Understand what your documents really mean, in your own language. Know what matters, what to do next, and what deserves a closer look.",
      hero_cta_primary: "Understand my document",
      hero_cta_sample: "Explore a sample",
      hero_tagline: "Because understanding shouldn't be a privilege.",
      how_title: "Designed for real-life paperwork",
      how_subtitle: "From rental agreements and bank letters to school circulars and government notices.",
      bento1_title: "Understand in your language",
      bento1_desc: "Read clear explanations in English, Hindi, or Gujarati while keeping exact original quotations intact and clickable.",
      bento2_title: "Never miss an important deadline",
      bento2_desc: "Actual deadlines are highlighted in red and can be exported as calendar reminders without inventing missing times.",
      bento3_title: "Know your responsibilities",
      bento3_desc: "Separate what the document requires you to do from optional questions you should ask before signing.",
      bento4_title: "Ask questions with confidence",
      bento4_desc: "Get document-specific suggested questions and answers strictly grounded in the uploaded pages.",
      bento5_title: "Listen instead of reading",
      bento5_desc: "Play, pause, resume, and adjust reading speed in your chosen language using your browser's speech voices.",
      privacy_title: "Stay in control of your documents",
      privacy_desc: "No account is required. Documents are held only in temporary server memory for your active session and expire automatically. You can delete your document and all extracted text at any time with one click.",
      upload_heading: "Let's understand your document.",
      upload_subheading: "Upload it in its original language. We'll help you make sense of it.",
      btn_back: "Back",
      tab_file: "Upload PDF or Photos",
      tab_paste: "Paste Text",
      dropzone_title: "Drag and drop a PDF or page photos here",
      btn_choose_files: "Choose files",
      btn_take_photo: "Take photo",
      btn_try_sample: "Try sample document",
      paste_label: "Paste document text below",
      explain_in: "Explain in:",
      btn_analyze: "Analyse document",
      privacy_notice_title: "Before you continue:",
      privacy_notice_body: "Your document content is sent to the configured external AI provider (Google Gemini) to generate your explanation. Samjho does not permanently store your file, and you can delete it from session memory immediately after reading.",
      simple_mode_label: "Make it even simpler",
      btn_delete_doc: "Delete my document and start over",
      read_aloud_label: "Read aloud:",
      sec_summary: "At a Glance",
      sec_key_info: "What Matters Most",
      missing_info_title: "Not mentioned in the document:",
      sec_checklist: "Your Next Steps",
      btn_reset_checklist: "Reset checklist",
      sec_concerns: "Worth a Closer Look",
      sec_ask: "Ask Samjho",
      ask_subtitle: "Ask a question about this document. Answers use only the uploaded document.",
      btn_ask: "Ask",
      compare_heading: "Compare Document Versions",
      cat_dates_deadlines: "Important Deadlines",
      cat_amounts_payments: "Payments and Amounts",
      cat_obligations_responsibilities: "Your Responsibilities",
      cat_consequences_non_compliance: "Consequences",
      verified_label: "Source verified",
      unverified_label: "Unverified reference",
      no_concerns_note: "No specific concerning clauses were flagged in this analysis. However, this is not a guarantee that the document is safe or complete. Always verify important terms against the original text or consult a qualified professional.",
      translating_msg: "Preparing your explanation...",
      simplifying_msg: "Simplifying your explanation...",
      retry_btn: "Retry",
      req_badge: "Required by document",
      opt_badge: "Optional clarification",
      inspect_source: "Inspect source",
      deadline_prefix: "Deadline:",
      export_ics: "Export .ics",
      why_clarify: "Why clarify:",
      possible_conseq: "Possible consequence:",
      question_to_ask: "Question to ask:",
      checking_doc: "Checking the document...",
      hide_orig: "Hide original document",
      show_orig: "Show original document",
    },
    hi: {
      nav_how: "यह कैसे काम करता है",
      nav_privacy: "गोपनीयता",
      nav_compare: "संस्करणों की तुलना",
      nav_start: "शुरू करें",
      hero_badge: "जटिल दस्तावेज़। सरल समझ।",
      hero_headline_pre: "महत्वपूर्ण दस्तावेज़।",
      hero_headline_mid: "अब",
      hero_headline_accent: "सरल भाषा में",
      hero_subtitle: "अपनी भाषा में समझें कि आपके दस्तावेज़ का असली अर्थ क्या है। जानें कि क्या महत्वपूर्ण है, आगे क्या करना है, और किस पर ध्यान देना चाहिए।",
      hero_cta_primary: "मेरा दस्तावेज़ समझें",
      hero_cta_sample: "नमूना देखें",
      hero_tagline: "क्योंकि समझना हर किसी का अधिकार होना चाहिए।",
      how_title: "रोज़मर्रा के कागज़ात के लिए बनाया गया",
      how_subtitle: "किराया अनुबंध और बैंक पत्रों से लेकर स्कूल परिपत्र और सरकारी नोटिस तक।",
      bento1_title: "अपनी भाषा में समझें",
      bento1_desc: "अंग्रेज़ी, हिन्दी या गुजराती में सरल स्पष्टीकरण पढ़ें और मूल उद्धरण की जाँच करें।",
      bento2_title: "कोई अंतिम तिथि न चूकें",
      bento2_desc: "महत्वपूर्ण समय-सीमाएँ लाल रंग में दिखती हैं और कैलेंडर रिमाइंडर के रूप में सेव की जा सकती हैं।",
      bento3_title: "अपनी जिम्मेदारियाँ जानें",
      bento3_desc: "दस्तावेज़ की अनिवार्य शर्तों और पूछने योग्य वैकल्पिक प्रश्नों को स्पष्ट रूप से अलग देखें।",
      bento4_title: "विश्वास के साथ प्रश्न पूछें",
      bento4_desc: "हर दस्तावेज़ के अनुसार तैयार सुझाए गए प्रश्न और केवल उसी दस्तावेज़ पर आधारित उत्तर पाएँ।",
      bento5_title: "पढ़ने के बजाय सुनें",
      bento5_desc: "अपनी चुनी हुई भाषा में स्पष्टीकरण सुनें, रोकें और गति बदलें।",
      privacy_title: "अपने दस्तावेज़ों पर नियंत्रण रखें",
      privacy_desc: "किसी खाते की आवश्यकता नहीं है। दस्तावेज़ केवल आपके सक्रिय सत्र के लिए अस्थायी सर्वर मेमोरी में रहते हैं और आप उन्हें एक क्लिक में हटा सकते हैं।",
      upload_heading: "आइए आपका दस्तावेज़ समझें।",
      upload_subheading: "इसे इसकी मूल भाषा में अपलोड करें। हम इसे समझने में आपकी मदद करेंगे।",
      btn_back: "वापस",
      tab_file: "PDF या फ़ोटो अपलोड करें",
      tab_paste: "टेक्स्ट पेस्ट करें",
      dropzone_title: "PDF या पन्नों की फ़ोटो यहाँ खींचें और छोड़ें",
      btn_choose_files: "फ़ाइलें चुनें",
      btn_take_photo: "फ़ोटो लें",
      btn_try_sample: "नमूना दस्तावेज़ आज़माएँ",
      paste_label: "नीचे दस्तावेज़ का टेक्स्ट पेस्ट करें",
      explain_in: "समझाने की भाषा:",
      btn_analyze: "दस्तावेज़ का विश्लेषण करें",
      privacy_notice_title: "आगे बढ़ने से पहले:",
      privacy_notice_body: "स्पष्टीकरण तैयार करने के लिए आपका दस्तावेज़ बाहरी AI प्रदाता (Google Gemini) को भेजा जाता है। समझो आपकी फ़ाइल को स्थायी रूप से संग्रहीत नहीं करता है।",
      simple_mode_label: "इसे और भी सरल बनाएँ",
      btn_delete_doc: "मेरा दस्तावेज़ हटाएँ और फिर से शुरू करें",
      read_aloud_label: "सुनें:",
      sec_summary: "एक नज़र में",
      sec_key_info: "सबसे महत्वपूर्ण बातें",
      missing_info_title: "दस्तावेज़ में उल्लेख नहीं है:",
      sec_checklist: "आपके अगले कदम",
      btn_reset_checklist: "सूची रीसेट करें",
      sec_concerns: "ध्यान से देखने योग्य बातें",
      sec_ask: "समझो से पूछें",
      ask_subtitle: "इस दस्तावेज़ के बारे में प्रश्न पूछें। उत्तर केवल अपलोड किए गए दस्तावेज़ पर आधारित होंगे।",
      btn_ask: "पूछें",
      compare_heading: "दस्तावेज़ के संस्करणों की तुलना करें",
      cat_dates_deadlines: "महत्वपूर्ण समय-सीमाएँ",
      cat_amounts_payments: "भुगतान और राशियाँ",
      cat_obligations_responsibilities: "आपकी जिम्मेदारियाँ",
      cat_consequences_non_compliance: "परिणाम",
      verified_label: "स्रोत सत्यापित",
      unverified_label: "असत्यापित संदर्भ",
      no_concerns_note: "इस विश्लेषण में कोई विशेष चिंताजनक शर्त नहीं मिली। हालाँकि, यह दस्तावेज़ के पूरी तरह सुरक्षित होने की गारंटी नहीं है।",
      translating_msg: "आपका विवरण तैयार किया जा रहा है...",
      simplifying_msg: "आपके विवरण को और सरल बनाया जा रहा है...",
      retry_btn: "पुनः प्रयास करें",
      req_badge: "दस्तावेज़ द्वारा आवश्यक",
      opt_badge: "वैकल्पिक स्पष्टीकरण",
      inspect_source: "स्रोत देखें",
      deadline_prefix: "अंतिम तिथि:",
      export_ics: "कैलेंडर (.ics)",
      why_clarify: "स्पष्ट क्यों करें:",
      possible_conseq: "संभावित परिणाम:",
      question_to_ask: "पूछने योग्य प्रश्न:",
      checking_doc: "दस्तावेज़ की जाँच की जा रही है...",
      hide_orig: "मूल दस्तावेज़ छिपाएँ",
      show_orig: "मूल दस्तावेज़ दिखाएँ",
    },
    gu: {
      nav_how: "તે કેવી રીતે કામ કરે છે",
      nav_privacy: "ગોપનીયતા",
      nav_compare: "આવૃત્તિઓની સરખામણી",
      nav_start: "શરૂ કરો",
      hero_badge: "જટિલ દસ્તાવેજો. સરળ સમજ.",
      hero_headline_pre: "મહત્વપૂર્ણ દસ્તાવેજો.",
      hero_headline_mid: "હવે",
      hero_headline_accent: "સરળ ભાષામાં",
      hero_subtitle: "તમારા દસ્તાવેજોનો સાચો અર્થ તમારી પોતાની ભાષામાં સમજો. શું મહત્વનું છે, આગળ શું કરવું અને કઈ બાબતો પર ધ્યાન આપવું તે જાણો.",
      hero_cta_primary: "મારો દસ્તાવેજ સમજો",
      hero_cta_sample: "નમૂનો જુઓ",
      hero_tagline: "કારણ કે સમજણ દરેકનો અધિકાર હોવો જોઈએ.",
      how_title: "રોજિંદા દસ્તાવેજો માટે બનાવેલ",
      how_subtitle: "ભાડા કરાર અને બેંક પત્રોથી લઈને શાળાના પરિપત્રો અને સરકારી નોટિસો સુધી.",
      bento1_title: "તમારી ભાષામાં સમજો",
      bento1_desc: "અંગ્રેજી, હિન્દી અથવા ગુજરાતીમાં સ્પષ્ટ સમજૂતી વાંચો અને મૂળ અવતરણ ચકાસો.",
      bento2_title: "મહત્વની અંતિમ તારીખ ન ચૂકો",
      bento2_desc: "ચોક્કસ અંતિમ તારીખો લાલ રંગમાં હાઇલાઇટ થાય છે અને કેલેન્ડર રિમાઇન્ડર તરીકે સાચવી શકાય છે.",
      bento3_title: "તમારી જવાબદારીઓ જાણો",
      bento3_desc: "દસ્તાવેજની ફરજિયાત શરતો અને પૂછવા જેવા વૈકલ્પિક પ્રશ્નોને સ્પષ્ટ રીતે અલગ જુઓ.",
      bento4_title: "વિશ્વાસ સાથે પ્રશ્નો પૂછો",
      bento4_desc: "દરેક દસ્તાવેજ મુજબના સૂચવેલા પ્રશ્નો અને ફક્ત અપલોડ કરેલા દસ્તાવેજ આધારિત જવાબો મેળવો.",
      bento5_title: "વાંચવાને બદલે સાંભળો",
      bento5_desc: "તમારી પસંદ કરેલી ભાષામાં સમજૂતી સાંભળો, થોભાવો અને ઝડપ બદલો.",
      privacy_title: "તમારા દસ્તાવેજો પર નિયંત્રણ રાખો",
      privacy_desc: "કોઈ એકાઉન્ટની જરૂર નથી. દસ્તાવેજો ફક્ત તમારા સક્રિય સત્ર માટે અસ્થાયી સર્વર મેમરીમાં રહે છે અને એક ક્લિકમાં કાઢી શકાય છે.",
      upload_heading: "ચાલો તમારો દસ્તાવેજ સમજીએ.",
      upload_subheading: "તેને તેની મૂળ ભાષામાં અપલોડ કરો. અમે તેને સમજવામાં તમારી મદદ કરીશું.",
      btn_back: "પાછા",
      tab_file: "PDF અથવા ફોટા અપલોડ કરો",
      tab_paste: "ટેક્સ્ટ પેસ્ટ કરો",
      dropzone_title: "PDF અથવા પાનાના ફોટા અહીં ખેંચો અને મૂકો",
      btn_choose_files: "ફાઇલો પસંદ કરો",
      btn_take_photo: "ફોટો લો",
      btn_try_sample: "નમૂના દસ્તાવેજ અજમાવો",
      paste_label: "નીચે દસ્તાવેજનો ટેક્સ્ટ પેસ્ટ કરો",
      explain_in: "સમજાવવાની ભાષા:",
      btn_analyze: "દસ્તાવેજનું વિશ્લેષણ કરો",
      privacy_notice_title: "આગળ વધતા પહેલા:",
      privacy_notice_body: "સમજૂતી તૈયાર કરવા માટે તમારો દસ્તાવેજ બાહ્ય AI પ્રદાતા (Google Gemini) ને મોકલવામાં આવે છે. સમજો તમારી ફાઇલ કાયમી ધોરણે સંગ્રહિત કરતું નથી.",
      simple_mode_label: "તેને વધુ સરળ બનાવો",
      btn_delete_doc: "મારો દસ્તાવેજ કાઢી નાખો અને ફરી શરૂ કરો",
      read_aloud_label: "સાંભળો:",
      sec_summary: "એક નજરમાં",
      sec_key_info: "સૌથી મહત્વપૂર્ણ બાબતો",
      missing_info_title: "દસ્તાવેજમાં ઉલ્લેખ નથી:",
      sec_checklist: "તમારા આગળના પગલાં",
      btn_reset_checklist: "સૂચિ રીસેટ કરો",
      sec_concerns: "ધ્યાનથી જોવા જેવી બાબતો",
      sec_ask: "સમજોને પૂછો",
      ask_subtitle: "આ દસ્તાવેજ વિશે પ્રશ્ન પૂછો. જવાબો ફક્ત અપલોડ કરેલા દસ્તાવેજ પર આધારિત હશે.",
      btn_ask: "પૂછો",
      compare_heading: "દસ્તાવેજની આવૃત્તિઓની સરખામણી કરો",
      cat_dates_deadlines: "મહત્વની અંતિમ તારીખો",
      cat_amounts_payments: "ચુકવણી અને રકમ",
      cat_obligations_responsibilities: "તમારી જવાબદારીઓ",
      cat_consequences_non_compliance: "પરિણામો",
      verified_label: "સ્ત્રોત ચકાસાયેલ",
      unverified_label: "અચકાસાયેલ સંદર્ભ",
      no_concerns_note: "આ વિશ્લેષણમાં કોઈ ખાસ ચિંતાજનક શરત મળી નથી. જોકે, આ દસ્તાવેજ સંપૂર્ણપણે સુરક્ષિત હોવાની ખાતરી નથી.",
      translating_msg: "તમારી સમજણ માટેનું વર્ણન તૈયાર થઈ રહ્યું છે...",
      simplifying_msg: "તમારી સમજૂતીને વધુ સરળ બનાવવામાં આવી રહી છે...",
      retry_btn: "ફરી પ્રયાસ કરો",
      req_badge: "દસ્તાવેજ મુજબ જરૂરી",
      opt_badge: "વૈકલ્પિક સ્પષ્ટતા",
      inspect_source: "મૂળ ભાગ જુઓ",
      deadline_prefix: "અંતિમ તારીખ:",
      export_ics: "કેલેન્ડર (.ics)",
      why_clarify: "શા માટે સ્પષ્ટતા કરવી:",
      possible_conseq: "સંભવિત પરિણામ:",
      question_to_ask: "પૂછવા જેવો પ્રશ્ન:",
      checking_doc: "દસ્તાવેજ તપાસી રહ્યા છીએ...",
      hide_orig: "મૂળ દસ્તાવેજ છુપાવો",
      show_orig: "મૂળ દસ્તાવેજ બતાવો",
    },
  };

  const DEMO_CARD_TRANSLATIONS = {
    en: {
      verified: "Source verified",
      origLabel: "Original Document · Page 1, P1-L013",
      title: "Plain-language explanation",
      beforeDeadline: "You must pay ₹12,000 rent by the ",
      deadline: "5th day of every month",
      afterDeadline: ".",
      concern: "Worth a closer look: 6-month deposit forfeiture",
    },
    hi: {
      verified: "स्रोत सत्यापित",
      origLabel: "मूल दस्तावेज़ · पृष्ठ 1, P1-L013",
      title: "सरल भाषा में स्पष्टीकरण",
      beforeDeadline: "आपको किराए के रूप में ₹12,000 ",
      deadline: "हर महीने की 5 तारीख तक",
      afterDeadline: " जमा करने होंगे।",
      concern: "ध्यान से देखें: 6 महीने से पहले छोड़ने पर जमा राशि जब्त",
    },
    gu: {
      verified: "સ્ત્રોત ચકાસાયેલ",
      origLabel: "મૂળ દસ્તાવેજ · પાનું 1, P1-L013",
      title: "સરળ ભાષામાં સમજૂતી",
      beforeDeadline: "તમારે દર મહિને ₹12,000 ભાડું ",
      deadline: "દરેક મહિનાની 5 તારીખ સુધીમાં",
      afterDeadline: " ચૂકવવું પડશે.",
      concern: "ધ્યાનથી જુઓ: 6 મહિના પહેલાં ખાલી કરવા પર ડિપોઝિટ જપ્ત",
    },
  };

  const state = {
    language: "en",
    activeRenderedLanguage: "en",
    activeRenderedSimpleMode: false,
    simpleMode: false,
    inputMode: "file",
    selectedFiles: [],
    currentDocument: null,
    currentAnalysis: null,
    documentExpired: false,
    clientTranslationCache: {},
    translationRequestId: 0,
    inFlightTranslationKey: null,
    currentPage: 1,
    highlightedLineIds: [],
    checklistCompleted: {},
    processingTimer: null,
    isAnalyzing: false,
    isAsking: false,
    fontScale: 100,
    theme: "light",
    sourceCollapsed: true,
    toastTimer: null,
  };

  const el = {
    landingSection: document.getElementById("landingSection"),
    uploadSection: document.getElementById("uploadSection"),
    resultsSection: document.getElementById("resultsSection"),
    compareSection: document.getElementById("compareSection"),

    globalLangSelect: document.getElementById("globalLangSelect"),
    uploadLangSelect: document.getElementById("uploadLangSelect"),
    resultsLangSelect: document.getElementById("resultsLangSelect"),

    fontDecreaseBtn: document.getElementById("fontDecreaseBtn"),
    fontIncreaseBtn: document.getElementById("fontIncreaseBtn"),
    themeToggleBtn: document.getElementById("themeToggleBtn"),
    themeToggleIcon: document.getElementById("themeToggleIcon"),
    mobileMenuBtn: document.getElementById("mobileMenuBtn"),
    mobileDrawer: document.getElementById("mobileDrawer"),
    mobileCompareBtn: document.getElementById("mobileCompareBtn"),

    navGetStartedBtn: document.getElementById("navGetStartedBtn"),
    navCompareBtn: document.getElementById("navCompareBtn"),
    brandHomeBtn: document.getElementById("brandHomeBtn"),
    heroUploadBtn: document.getElementById("heroUploadBtn"),
    heroSampleBtn: document.getElementById("heroSampleBtn"),
    backToLandingBtn: document.getElementById("backToLandingBtn"),

    tabFileBtn: document.getElementById("tabFileBtn"),
    tabPasteBtn: document.getElementById("tabPasteBtn"),
    fileUploadPanel: document.getElementById("fileUploadPanel"),
    pasteTextPanel: document.getElementById("pasteTextPanel"),
    dropzone: document.getElementById("dropzone"),
    fileInput: document.getElementById("fileInput"),
    cameraInput: document.getElementById("cameraInput"),
    chooseFilesBtn: document.getElementById("chooseFilesBtn"),
    cameraCaptureBtn: document.getElementById("cameraCaptureBtn"),
    uploadSampleBtn: document.getElementById("uploadSampleBtn"),
    clearFilesBtn: document.getElementById("clearFilesBtn"),
    filePreviewBox: document.getElementById("filePreviewBox"),
    previewFilename: document.getElementById("previewFilename"),
    previewFileType: document.getElementById("previewFileType"),
    previewFileSize: document.getElementById("previewFileSize"),
    previewPageCount: document.getElementById("previewPageCount"),
    previewThumbStrip: document.getElementById("previewThumbStrip"),
    pastedTextArea: document.getElementById("pastedTextArea"),
    analyzeBtn: document.getElementById("analyzeBtn"),
    uploadErrorBox: document.getElementById("uploadErrorBox"),
    processingBox: document.getElementById("processingBox"),
    processingStepsList: document.getElementById("processingStepsList"),

    simpleModeToggle: document.getElementById("simpleModeToggle"),
    toggleSourcePanelBtn: document.getElementById("toggleSourcePanelBtn"),
    toggleSourceLabel: document.getElementById("toggleSourceLabel"),
    resultsGrid: document.getElementById("resultsGrid"),
    deleteDocBtn: document.getElementById("deleteDocBtn"),
    openCompareFromResultsBtn: document.getElementById("openCompareFromResultsBtn"),
    translationStatusBox: document.getElementById("translationStatusBox"),
    resultsErrorBox: document.getElementById("resultsErrorBox"),
    extractionWarningsBox: document.getElementById("extractionWarningsBox"),
    disclaimerBox: document.getElementById("disclaimerBox"),

    sourceDocTitle: document.getElementById("sourceDocTitle"),
    sourceDocMeta: document.getElementById("sourceDocMeta"),
    prevPageBtn: document.getElementById("prevPageBtn"),
    nextPageBtn: document.getElementById("nextPageBtn"),
    pageIndicator: document.getElementById("pageIndicator"),
    sourcePageImage: document.getElementById("sourcePageImage"),
    sourceLinesContainer: document.getElementById("sourceLinesContainer"),

    docTypeBadge: document.getElementById("docTypeBadge"),
    summaryText: document.getElementById("summaryText"),
    keyFactsContainer: document.getElementById("keyFactsContainer"),
    missingInfoBox: document.getElementById("missingInfoBox"),
    missingInfoList: document.getElementById("missingInfoList"),
    checklistProgressText: document.getElementById("checklistProgressText"),
    checklistProgressBar: document.getElementById("checklistProgressBar"),
    checklistContainer: document.getElementById("checklistContainer"),
    resetChecklistBtn: document.getElementById("resetChecklistBtn"),
    concernsContainer: document.getElementById("concernsContainer"),

    suggestedQuestions: document.getElementById("suggestedQuestions"),
    chatForm: document.getElementById("chatForm"),
    chatInput: document.getElementById("chatInput"),
    chatSubmitBtn: document.getElementById("chatSubmitBtn"),
    chatMessages: document.getElementById("chatMessages"),

    closeCompareBtn: document.getElementById("closeCompareBtn"),
    compareOldInput: document.getElementById("compareOldInput"),
    compareNewInput: document.getElementById("compareNewInput"),
    compareSampleBtn: document.getElementById("compareSampleBtn"),
    runCompareBtn: document.getElementById("runCompareBtn"),
    compareErrorBox: document.getElementById("compareErrorBox"),
    compareResultsBox: document.getElementById("compareResultsBox"),

    toast: document.getElementById("toast"),
  };

  function t(key) {
    const dict = UI_STRINGS[state.language] || UI_STRINGS.en;
    return dict[key] || UI_STRINGS.en[key] || key;
  }

  function showToast(message) {
    if (!el.toast || !message) return;
    el.toast.textContent = message;
    el.toast.classList.remove("hidden");
    if (state.toastTimer) clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(() => {
      el.toast.classList.add("hidden");
    }, 2800);
  }

  // --------------------------------------------------------------------------
  // Theme & Font Size Accessibility Controls (never reset doc or speech)
  // --------------------------------------------------------------------------

  function applyTheme(theme) {
    state.theme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    try {
      localStorage.setItem(STORAGE_THEME_KEY, state.theme);
    } catch (_e) {
      // Ignore storage restrictions
    }
    if (el.themeToggleBtn && el.themeToggleIcon) {
      const nextLabel = state.theme === "dark" ? "Switch to light theme" : "Switch to dark theme";
      el.themeToggleBtn.setAttribute("aria-label", nextLabel);
      el.themeToggleBtn.setAttribute("title", nextLabel);
      el.themeToggleIcon.setAttribute("data-lucide", state.theme === "dark" ? "sun" : "moon");
      if (window.lucide && typeof window.lucide.createIcons === "function") {
        window.lucide.createIcons();
      }
    }
  }

  function initTheme() {
    let saved = null;
    try {
      saved = localStorage.getItem(STORAGE_THEME_KEY);
    } catch (_e) {
      saved = null;
    }
    if (saved === "light" || saved === "dark") {
      applyTheme(saved);
    } else {
      const prefersDark =
        window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
      applyTheme(prefersDark ? "dark" : "light");
    }
  }

  function applyFontScale(scale) {
    const valid = FONT_SCALES.includes(scale) ? scale : 100;
    state.fontScale = valid;
    document.documentElement.style.setProperty("--font-scale", String(valid / 100));
    try {
      localStorage.setItem(STORAGE_FONT_KEY, String(valid));
    } catch (_e) {
      // Ignore storage restrictions
    }
    const minScale = FONT_SCALES[0];
    const maxScale = FONT_SCALES[FONT_SCALES.length - 1];
    if (el.fontDecreaseBtn) {
      el.fontDecreaseBtn.disabled = valid <= minScale;
      el.fontDecreaseBtn.title = `Decrease font size (${valid}%)`;
    }
    if (el.fontIncreaseBtn) {
      el.fontIncreaseBtn.disabled = valid >= maxScale;
      el.fontIncreaseBtn.title = `Increase font size (${valid}%)`;
    }
  }

  function initFontScale() {
    let saved = 100;
    try {
      const raw = localStorage.getItem(STORAGE_FONT_KEY);
      if (raw) saved = parseInt(raw, 10);
    } catch (_e) {
      saved = 100;
    }
    applyFontScale(FONT_SCALES.includes(saved) ? saved : 100);
  }

  function applyInterfaceTranslations() {
    document.documentElement.lang = state.language;
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key) node.textContent = t(key);
    });
    el.globalLangSelect.value = state.language;
    el.uploadLangSelect.value = state.language;
    el.resultsLangSelect.value = state.language;
    if (speechController) {
      speechController.setLanguageIndicator(state.language);
    }
    if (el.toggleSourceLabel) {
      el.toggleSourceLabel.textContent = state.sourceCollapsed ? t("show_orig") : t("hide_orig");
    }
  }

  function showView(viewName) {
    el.landingSection.classList.toggle("hidden", viewName !== "landing");
    el.uploadSection.classList.toggle("hidden", viewName !== "upload");
    el.resultsSection.classList.toggle("hidden", viewName !== "results");
    el.compareSection.classList.toggle("hidden", viewName !== "compare");
    if (el.mobileDrawer) {
      el.mobileDrawer.classList.remove("open");
      if (el.mobileMenuBtn) el.mobileMenuBtn.setAttribute("aria-expanded", "false");
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function showAlert(box, message) {
    if (!message) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = message;
    box.classList.remove("hidden");
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  // --------------------------------------------------------------------------
  // Safe Deadline Highlighting (DOM nodes only, zero innerHTML)
  // --------------------------------------------------------------------------

  function appendHighlightedText(container, text, deadlines) {
    container.replaceChildren();
    const source = String(text || "");
    const terms = Array.isArray(deadlines)
      ? deadlines
          .map((d) => String(d || "").trim())
          .filter((d) => d.length >= 3)
          .sort((a, b) => b.length - a.length)
      : [];

    if (!terms.length || !source) {
      container.appendChild(document.createTextNode(source));
      return;
    }

    const escaped = terms.map((d) => d.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const regex = new RegExp(`(${escaped.join("|")})`, "gi");
    const parts = source.split(regex);

    parts.forEach((part) => {
      if (!part) return;
      const isDeadline = terms.some((d) => d.toLowerCase() === part.toLowerCase());
      if (isDeadline) {
        const mark = document.createElement("span");
        mark.className = "deadline-highlight";
        mark.setAttribute("aria-label", `Important deadline: ${part}`);
        mark.textContent = part;
        container.appendChild(mark);
      } else {
        container.appendChild(document.createTextNode(part));
      }
    });
  }

  function setSelectedFiles(fileList) {
    const files = Array.from(fileList || []);
    state.selectedFiles = files;
    showAlert(el.uploadErrorBox, "");

    if (!files.length) {
      el.filePreviewBox.classList.add("hidden");
      el.previewThumbStrip.replaceChildren();
      return;
    }

    const totalBytes = files.reduce((acc, f) => acc + f.size, 0);
    const first = files[0];
    el.previewFilename.textContent =
      files.length === 1 ? first.name : `${first.name} (+${files.length - 1} more)`;
    el.previewFileType.textContent = `Type: ${first.type || "Unknown"}`;
    el.previewFileSize.textContent = `Size: ${formatBytes(totalBytes)}`;
    el.previewPageCount.textContent =
      first.type === "application/pdf" ? "Pages: Checked on upload" : `Pages: ${files.length} photo(s)`;

    el.previewThumbStrip.replaceChildren();
    files.forEach((file) => {
      if (file.type && file.type.startsWith("image/")) {
        const img = document.createElement("img");
        img.alt = file.name;
        const reader = new FileReader();
        reader.onload = (e) => {
          img.src = e.target.result;
        };
        reader.readAsDataURL(file);
        el.previewThumbStrip.appendChild(img);
      }
    });

    el.filePreviewBox.classList.remove("hidden");
  }

  function startProcessingIndicator() {
    el.processingBox.classList.remove("hidden");
    const items = Array.from(el.processingStepsList.querySelectorAll("li"));
    let step = 0;
    const update = () => {
      items.forEach((li, idx) => {
        li.classList.toggle("active", idx === step);
        li.classList.toggle("done", idx < step);
      });
    };
    update();
    state.processingTimer = window.setInterval(() => {
      if (step < items.length - 1) {
        step += 1;
        update();
      }
    }, 2200);
  }

  function stopProcessingIndicator() {
    if (state.processingTimer) {
      clearInterval(state.processingTimer);
      state.processingTimer = null;
    }
    el.processingBox.classList.add("hidden");
  }

  function setBusy(isBusy) {
    state.isAnalyzing = isBusy;
    el.analyzeBtn.disabled = isBusy;
    el.heroSampleBtn.disabled = isBusy;
    el.uploadSampleBtn.disabled = isBusy;
  }

  function showUploadErrorWithRetry(message, useSample) {
    el.uploadErrorBox.replaceChildren();
    el.uploadErrorBox.appendChild(document.createTextNode(`${message} `));
    const retryBtn = document.createElement("button");
    retryBtn.type = "button";
    retryBtn.className = "btn btn-secondary btn-sm";
    retryBtn.style.marginLeft = "0.5rem";
    retryBtn.textContent = t("retry_btn");
    retryBtn.addEventListener("click", () => {
      runAnalysisRequest({ useSample });
    });
    el.uploadErrorBox.appendChild(retryBtn);
    el.uploadErrorBox.classList.remove("hidden");
  }

  async function runAnalysisRequest({ useSample = false } = {}) {
    if (state.isAnalyzing) return; // Prevent duplicate analysis requests
    if (speechController) speechController.stop();
    showAlert(el.uploadErrorBox, "");

    const formData = new FormData();
    formData.append("language", state.language);
    formData.append("simple_mode", String(state.simpleMode));

    if (useSample) {
      formData.append("use_sample", "true");
    } else if (state.inputMode === "file") {
      if (!state.selectedFiles.length) {
        showAlert(el.uploadErrorBox, "Please select a PDF or page photo, or try the sample document.");
        return;
      }
      state.selectedFiles.forEach((file) => formData.append("files", file));
    } else {
      const text = (el.pastedTextArea.value || "").trim();
      if (text.length < 20) {
        showAlert(el.uploadErrorBox, "Please paste at least 20 characters of document text.");
        return;
      }
      formData.append("pasted_text", text);
    }

    setBusy(true);
    if (useSample) {
      showView("upload");
    }
    startProcessingIndicator();

    try {
      const resp = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
      });
      let data = {};
      try {
        data = await resp.json();
      } catch (_jsonErr) {
        data = { error: "The server returned an unexpected response. Please try again." };
      }

      if (!resp.ok) {
        // Preserve selected document & language so user can retry easily
        showUploadErrorWithRetry(data.error || "Analysis failed. Please try again.", useSample);
        return;
      }

      // Clear all previous document data & translation cache before rendering the new document
      state.currentDocument = data.document;
      state.currentAnalysis = data.analysis;
      state.documentExpired = false;
      state.activeRenderedLanguage = state.language;
      state.activeRenderedSimpleMode = state.simpleMode;
      state.clientTranslationCache = {};
      state.clientTranslationCache[`${data.document.document_id}:${state.language}:${state.simpleMode}`] = data.analysis;
      state.currentPage = 1;
      state.highlightedLineIds = [];
      state.checklistCompleted = {};
      el.resultsLangSelect.disabled = false;
      el.simpleModeToggle.disabled = false;
      el.chatInput.disabled = false;
      el.chatSubmitBtn.disabled = false;
      // Hide original document panel by default for every newly analysed document
      state.sourceCollapsed = true;
      el.resultsGrid.classList.add("source-collapsed");
      if (el.toggleSourcePanelBtn) el.toggleSourcePanelBtn.setAttribute("aria-expanded", "false");
      if (el.toggleSourceLabel) el.toggleSourceLabel.textContent = t("show_orig");
      el.suggestedQuestions.replaceChildren();
      el.chatMessages.replaceChildren();
      showAlert(el.translationStatusBox, "");
      showAlert(el.resultsErrorBox, "");

      renderResults();
      showView("results");
      showToast("Document analysis ready");
    } catch (_err) {
      showUploadErrorWithRetry(
        "Network error while contacting the server. Your document selection is preserved.",
        useSample
      );
    } finally {
      stopProcessingIndicator();
      setBusy(false);
    }
  }

  function handleDocumentExpired(message) {
    state.documentExpired = true;
    el.chatInput.disabled = true;
    el.chatSubmitBtn.disabled = true;
    el.simpleModeToggle.disabled = true;

    el.resultsErrorBox.replaceChildren();
    el.resultsErrorBox.appendChild(
      document.createTextNode(
        `${message || "Your document session has expired."} Your current results remain visible below. `
      )
    );
    const reuploadBtn = document.createElement("button");
    reuploadBtn.type = "button";
    reuploadBtn.className = "btn btn-primary btn-sm";
    reuploadBtn.style.marginLeft = "0.5rem";
    reuploadBtn.textContent = "Upload document again";
    reuploadBtn.addEventListener("click", () => {
      if (speechController) speechController.stop();
      showView("upload");
    });
    el.resultsErrorBox.appendChild(reuploadBtn);
    el.resultsErrorBox.classList.remove("hidden");
  }

  function showTranslationErrorWithRetry(message, targetLang, targetSimple) {
    el.resultsErrorBox.replaceChildren();
    el.resultsErrorBox.appendChild(document.createTextNode(`${message} `));
    const retryBtn = document.createElement("button");
    retryBtn.type = "button";
    retryBtn.className = "btn btn-secondary btn-sm";
    retryBtn.style.marginLeft = "0.5rem";
    retryBtn.textContent = t("retry_btn");
    retryBtn.addEventListener("click", () => {
      handleLanguageOrSimpleModeChange(targetLang, targetSimple);
    });
    el.resultsErrorBox.appendChild(retryBtn);
    el.resultsErrorBox.classList.remove("hidden");
  }

  async function handleLanguageOrSimpleModeChange(newLang, newSimpleMode) {
    if (speechController && (newLang !== state.language || newSimpleMode !== state.simpleMode)) {
      speechController.stop();
    }
    state.language = newLang;
    state.simpleMode = newSimpleMode;
    applyInterfaceTranslations();

    if (!state.currentDocument) return;

    const docId = state.currentDocument.document_id;
    const cacheKey = `${docId}:${newLang}:${newSimpleMode}`;
    showAlert(el.resultsErrorBox, "");

    // Instant client-side cache hit (< 5ms, zero network request)
    if (state.clientTranslationCache[cacheKey]) {
      state.translationRequestId += 1;
      state.inFlightTranslationKey = null;
      showAlert(el.translationStatusBox, "");
      state.currentAnalysis = state.clientTranslationCache[cacheKey];
      state.activeRenderedLanguage = newLang;
      state.activeRenderedSimpleMode = newSimpleMode;
      renderResults();
      return;
    }

    // Deduplicate simultaneous identical request
    if (state.inFlightTranslationKey === cacheKey) {
      return;
    }

    if (state.documentExpired) {
      state.language = state.activeRenderedLanguage;
      state.simpleMode = state.activeRenderedSimpleMode;
      el.simpleModeToggle.checked = state.simpleMode;
      applyInterfaceTranslations();
      handleDocumentExpired("Your document session has expired on the server.");
      return;
    }

    const reqId = ++state.translationRequestId;
    state.inFlightTranslationKey = cacheKey;
    const statusMsg =
      newSimpleMode && newLang === state.activeRenderedLanguage
        ? t("simplifying_msg")
        : t("translating_msg");
    showAlert(el.translationStatusBox, statusMsg);

    try {
      const resp = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          document_id: docId,
          language: newLang,
          simple_mode: newSimpleMode,
        }),
      });
      const data = await resp.json();

      // Ignore stale responses if the user switched language again while waiting
      if (reqId !== state.translationRequestId) {
        return;
      }

      if (!resp.ok) {
        // Retain previous complete explanation and revert selector to active rendered language
        state.language = state.activeRenderedLanguage;
        state.simpleMode = state.activeRenderedSimpleMode;
        el.simpleModeToggle.checked = state.simpleMode;
        applyInterfaceTranslations();
        if (resp.status === 404) {
          handleDocumentExpired(data.error);
        } else {
          showTranslationErrorWithRetry(
            data.error || "Could not complete translation.",
            newLang,
            newSimpleMode
          );
        }
        return;
      }

      state.clientTranslationCache[cacheKey] = data.analysis;
      state.currentAnalysis = data.analysis;
      state.activeRenderedLanguage = newLang;
      state.activeRenderedSimpleMode = newSimpleMode;
      renderResults();
      showToast("Explanation updated");
    } catch (_err) {
      if (reqId !== state.translationRequestId) {
        return;
      }
      state.language = state.activeRenderedLanguage;
      state.simpleMode = state.activeRenderedSimpleMode;
      el.simpleModeToggle.checked = state.simpleMode;
      applyInterfaceTranslations();
      showTranslationErrorWithRetry(
        "Network error while updating explanation.",
        newLang,
        newSimpleMode
      );
    } finally {
      if (reqId === state.translationRequestId) {
        state.inFlightTranslationKey = null;
        showAlert(el.translationStatusBox, "");
      }
    }
  }

  function createVerifiedBadge(verified) {
    const span = document.createElement("span");
    span.className = verified ? "badge badge-verified" : "badge badge-unverified";
    span.textContent = verified ? t("verified_label") : t("unverified_label");
    return span;
  }

  function createCitationButton(page, lineIds) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "citation-btn";
    const lineLabel = lineIds && lineIds.length ? ` · ${lineIds.join(", ")}` : "";
    btn.textContent = `${t("inspect_source")}: Page ${page}${lineLabel}`;
    btn.addEventListener("click", () => {
    if (state.sourceCollapsed) {
      state.sourceCollapsed = false;
      el.resultsGrid.classList.remove("source-collapsed");
      el.toggleSourceLabel.textContent = t("hide_orig");
      el.toggleSourcePanelBtn.setAttribute("aria-expanded", "true");
    }
      jumpToSource(page, lineIds || []);
    });
    return btn;
  }

  function jumpToSource(pageNum, lineIds) {
    if (!state.currentDocument) return;
    const maxPages = state.currentDocument.page_count || 1;
    state.currentPage = Math.max(1, Math.min(pageNum, maxPages));
    state.highlightedLineIds = Array.isArray(lineIds) ? lineIds : [];
    renderSourceViewer();

    if (state.highlightedLineIds.length) {
      const target = el.sourceLinesContainer.querySelector(".source-line.highlighted");
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  }

  function renderSourceViewer() {
    const doc = state.currentDocument;
    if (!doc) return;

    el.sourceDocTitle.textContent = doc.filename;
    el.sourceDocMeta.textContent = `${doc.page_count} page(s) · ${formatBytes(doc.size_bytes)}`;
    el.pageIndicator.textContent = `${state.currentPage} / ${doc.page_count}`;
    el.prevPageBtn.disabled = state.currentPage <= 1;
    el.nextPageBtn.disabled = state.currentPage >= doc.page_count;

    const pageObj = (doc.pages || []).find((p) => p.page_number === state.currentPage);
    el.sourceLinesContainer.replaceChildren();

    if (!pageObj) return;

    if (pageObj.preview_data_url) {
      el.sourcePageImage.src = pageObj.preview_data_url;
      el.sourcePageImage.classList.remove("hidden");
    } else {
      el.sourcePageImage.classList.add("hidden");
      el.sourcePageImage.removeAttribute("src");
    }

    const highlightSet = new Set(state.highlightedLineIds);
    (pageObj.lines || []).forEach((ln) => {
      const row = document.createElement("div");
      row.className = highlightSet.has(ln.line_id) ? "source-line highlighted" : "source-line";

      const idSpan = document.createElement("span");
      idSpan.className = "line-id-tag";
      idSpan.textContent = ln.line_id;

      const textSpan = document.createElement("span");
      textSpan.textContent = ln.text;

      row.appendChild(idSpan);
      row.appendChild(textSpan);
      el.sourceLinesContainer.appendChild(row);
    });
  }

  async function exportCalendarEvent(title, deadline, description, confirmed = false) {
    try {
      const resp = await fetch("/api/calendar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, deadline, description, confirmed }),
      });
      if (!resp.ok) {
        const err = await resp.json();
        if (err.error && err.error.includes("confirm") && !confirmed) {
          if (window.confirm(`${err.error}\n\nExport anyway?`)) {
            return exportCalendarEvent(title, deadline, description, true);
          }
          return;
        }
        window.alert(err.error || "Could not export calendar event.");
        return;
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "samjho-deadline.ics";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast("Calendar reminder downloaded");
    } catch (_err) {
      window.alert("Network error while generating calendar file.");
    }
  }

  function renderKeyFacts(analysis) {
    el.keyFactsContainer.replaceChildren();
    const deadlines = analysis.deadlines_to_highlight || [];
    const categories = [
      "dates_deadlines",
      "amounts_payments",
      "obligations_responsibilities",
      "consequences_non_compliance",
    ];

    categories.forEach((cat) => {
      const items = (analysis.key_facts || []).filter((f) => f.category === cat);
      if (!items.length) return;

      const heading = document.createElement("div");
      heading.className = "facts-category-title";
      heading.textContent = t(`cat_${cat}`);
      el.keyFactsContainer.appendChild(heading);

      const grid = document.createElement("div");
      grid.className = "facts-bento-grid";

      items.forEach((fact) => {
        const card = document.createElement("div");
        card.className = "fact-card";

        const header = document.createElement("div");
        header.className = "fact-header";

        const label = document.createElement("span");
        label.className = "fact-label";
        label.textContent = fact.label;

        const val = document.createElement("span");
        val.className = "fact-value";
        if (cat === "dates_deadlines") {
          appendHighlightedText(val, fact.original_value, deadlines);
        } else {
          val.textContent = fact.original_value;
        }

        header.appendChild(label);
        header.appendChild(val);
        card.appendChild(header);

        const exp = document.createElement("p");
        exp.style.margin = "0.35rem 0 0.55rem";
        appendHighlightedText(exp, fact.explanation, deadlines);
        card.appendChild(exp);

        const metaRow = document.createElement("div");
        metaRow.style.display = "flex";
        metaRow.style.flexWrap = "wrap";
        metaRow.style.gap = "0.45rem";
        metaRow.style.alignItems = "center";

        metaRow.appendChild(createVerifiedBadge(Boolean(fact.verified)));
        metaRow.appendChild(createCitationButton(fact.page, fact.line_ids));

        if (
          cat === "dates_deadlines" &&
          fact.original_value &&
          !fact.original_value.toLowerCase().includes("not mentioned")
        ) {
          const calBtn = document.createElement("button");
          calBtn.type = "button";
          calBtn.className = "citation-btn";
          calBtn.textContent = t("export_ics");
          calBtn.addEventListener("click", () => {
            exportCalendarEvent(fact.label, fact.original_value, fact.explanation);
          });
          metaRow.appendChild(calBtn);
        }

        card.appendChild(metaRow);

        if (fact.quote) {
          const q = document.createElement("div");
          q.className = "quote-box";
          q.textContent = `"${fact.quote}"`;
          card.appendChild(q);
        }

        grid.appendChild(card);
      });

      el.keyFactsContainer.appendChild(grid);
    });

    if (analysis.missing_information && analysis.missing_information.length) {
      el.missingInfoList.replaceChildren();
      analysis.missing_information.forEach((m) => {
        const li = document.createElement("li");
        li.textContent = m;
        el.missingInfoList.appendChild(li);
      });
      el.missingInfoBox.classList.remove("hidden");
    } else {
      el.missingInfoBox.classList.add("hidden");
    }
  }

  function updateChecklistProgress(total) {
    const completedCount = Object.values(state.checklistCompleted).filter(Boolean).length;
    el.checklistProgressText.textContent = `${completedCount} of ${total} completed`;
    const pct = total > 0 ? Math.round((completedCount / total) * 100) : 0;
    el.checklistProgressBar.style.width = `${pct}%`;
  }

  function renderChecklist(analysis) {
    el.checklistContainer.replaceChildren();
    const items = analysis.checklist || [];
    const deadlines = analysis.deadlines_to_highlight || [];
    updateChecklistProgress(items.length);

    if (!items.length) {
      const empty = document.createElement("p");
      empty.textContent = "No specific action items were extracted from this document.";
      el.checklistContainer.appendChild(empty);
      return;
    }

    items.forEach((item, idx) => {
      const itemId = item.id || `task-${idx + 1}`;
      const row = document.createElement("div");
      const isDone = Boolean(state.checklistCompleted[itemId]);
      row.className = isDone ? "checklist-item completed" : "checklist-item";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = isDone;
      checkbox.id = `chk-${itemId}`;
      checkbox.setAttribute("aria-label", item.action);
      checkbox.addEventListener("change", () => {
        state.checklistCompleted[itemId] = checkbox.checked;
        row.classList.toggle("completed", checkbox.checked);
        updateChecklistProgress(items.length);
      });

      const body = document.createElement("div");
      body.style.flex = "1";

      const topRow = document.createElement("div");
      topRow.style.display = "flex";
      topRow.style.flexWrap = "wrap";
      topRow.style.gap = "0.5rem";
      topRow.style.alignItems = "center";

      const title = document.createElement("label");
      title.className = "checklist-title";
      title.setAttribute("for", checkbox.id);
      title.style.fontWeight = "700";
      title.textContent = item.action;

      const typeBadge = document.createElement("span");
      typeBadge.className =
        item.action_type === "required" ? "badge badge-required" : "badge badge-optional";
      typeBadge.textContent =
        item.action_type === "required" ? t("req_badge") : t("opt_badge");

      topRow.appendChild(title);
      topRow.appendChild(typeBadge);
      body.appendChild(topRow);

      const desc = document.createElement("p");
      desc.style.margin = "0.35rem 0";
      const combinedDeadlines = item.deadline ? [...deadlines, item.deadline] : deadlines;
      appendHighlightedText(desc, item.description, combinedDeadlines);
      body.appendChild(desc);

      if (item.deadline) {
        const dlRow = document.createElement("div");
        dlRow.style.display = "flex";
        dlRow.style.flexWrap = "wrap";
        dlRow.style.alignItems = "center";
        dlRow.style.gap = "0.5rem";
        dlRow.style.marginBottom = "0.35rem";

        const dlLabel = document.createElement("span");
        dlLabel.style.fontSize = "0.86rem";
        dlLabel.style.fontWeight = "600";
        dlLabel.textContent = `${t("deadline_prefix")} `;
        const dlVal = document.createElement("span");
        dlVal.className = "deadline-highlight";
        dlVal.setAttribute("aria-label", `Important deadline: ${item.deadline}`);
        dlVal.textContent = item.deadline;
        dlLabel.appendChild(dlVal);
        dlRow.appendChild(dlLabel);

        const calBtn = document.createElement("button");
        calBtn.type = "button";
        calBtn.className = "citation-btn";
        calBtn.style.marginTop = "0";
        calBtn.textContent = t("export_ics");
        calBtn.addEventListener("click", () => {
          exportCalendarEvent(item.action, item.deadline, item.description);
        });
        dlRow.appendChild(calBtn);
        body.appendChild(dlRow);
      }

      const refRow = document.createElement("div");
      refRow.style.display = "flex";
      refRow.style.flexWrap = "wrap";
      refRow.style.gap = "0.45rem";
      refRow.appendChild(createVerifiedBadge(Boolean(item.verified)));
      refRow.appendChild(createCitationButton(item.page, item.line_ids));
      body.appendChild(refRow);

      row.appendChild(checkbox);
      row.appendChild(body);
      el.checklistContainer.appendChild(row);
    });
  }

  function renderConcerns(analysis) {
    el.concernsContainer.replaceChildren();
    const concerns = analysis.concerns || [];
    const deadlines = analysis.deadlines_to_highlight || [];

    if (!concerns.length) {
      const note = document.createElement("div");
      note.className = "alert alert-info";
      note.textContent = t("no_concerns_note");
      el.concernsContainer.appendChild(note);
      return;
    }

    const catLabels = {
      needs_clarification: "Needs clarification",
      important_obligation: "Important obligation",
      potential_concern: "Potential concern",
    };

    concerns.forEach((c) => {
      const card = document.createElement("div");
      card.className = "concern-card";
      card.style.marginBottom = "0.8rem";

      const header = document.createElement("div");
      header.className = "fact-header";

      const title = document.createElement("strong");
      title.textContent = c.title;

      const catBadge = document.createElement("span");
      catBadge.className = "badge badge-concern";
      catBadge.textContent = catLabels[c.category] || c.category;

      header.appendChild(title);
      header.appendChild(catBadge);
      card.appendChild(header);

      const reason = document.createElement("p");
      reason.style.margin = "0.4rem 0";
      appendHighlightedText(reason, `${t("why_clarify")} ${c.reason}`, deadlines);
      card.appendChild(reason);

      const conseq = document.createElement("p");
      conseq.style.margin = "0.35rem 0";
      conseq.style.fontSize = "0.92rem";
      appendHighlightedText(conseq, `${t("possible_conseq")} ${c.possible_consequence}`, deadlines);
      card.appendChild(conseq);

      const ask = document.createElement("p");
      ask.style.margin = "0.35rem 0 0.5rem";
      ask.style.fontWeight = "600";
      ask.textContent = `${t("question_to_ask")} "${c.question_to_ask}"`;
      card.appendChild(ask);

      const meta = document.createElement("div");
      meta.style.display = "flex";
      meta.style.flexWrap = "wrap";
      meta.style.gap = "0.45rem";
      meta.appendChild(createVerifiedBadge(Boolean(c.verified)));
      meta.appendChild(createCitationButton(c.page, c.line_ids));
      card.appendChild(meta);

      if (c.quote) {
        const q = document.createElement("div");
        q.className = "quote-box";
        q.textContent = `"${c.quote}"`;
        card.appendChild(q);
      }

      el.concernsContainer.appendChild(card);
    });
  }

  function renderSuggestedQuestions(analysis) {
    el.suggestedQuestions.replaceChildren();
    const questions = analysis.suggested_questions || [];
    questions.forEach((qText) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.textContent = qText;
      btn.addEventListener("click", () => {
        el.chatInput.value = qText;
        submitQuestion(qText);
      });
      el.suggestedQuestions.appendChild(btn);
    });
  }

  function renderResults() {
    const analysis = state.currentAnalysis;
    if (!analysis) return;

    renderSourceViewer();
    el.disclaimerBox.textContent = analysis.disclaimer || "";

    const warnings = analysis.extraction_warnings || [];
    if (warnings.length) {
      el.extractionWarningsBox.textContent = warnings.join(" ");
      el.extractionWarningsBox.classList.remove("hidden");
    } else {
      el.extractionWarningsBox.classList.add("hidden");
    }

    el.docTypeBadge.textContent = analysis.document_type || "Document";
    appendHighlightedText(el.summaryText, analysis.summary || "", analysis.deadlines_to_highlight || []);

    renderKeyFacts(analysis);
    renderChecklist(analysis);
    renderConcerns(analysis);
    renderSuggestedQuestions(analysis);
  }

  async function submitQuestion(questionText) {
    if (!state.currentDocument || state.isAsking) return;
    const q = (questionText || "").trim();
    if (!q) return;

    state.isAsking = true;
    el.chatSubmitBtn.disabled = true;
    el.chatInput.value = "";

    const bubble = document.createElement("div");
    bubble.className = "chat-bubble";

    const qDiv = document.createElement("div");
    qDiv.className = "chat-question";
    qDiv.textContent = `Q: ${q}`;
    bubble.appendChild(qDiv);

    const aDiv = document.createElement("div");
    aDiv.textContent = t("checking_doc");
    bubble.appendChild(aDiv);
    el.chatMessages.prepend(bubble);

    try {
      const resp = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          document_id: state.currentDocument.document_id,
          question: q,
          language: state.language,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        aDiv.textContent = data.error || "Could not answer the question.";
        aDiv.style.color = "var(--color-error)";
        if (resp.status === 404) {
          handleDocumentExpired(data.error);
        }
        return;
      }

      const chatDeadlines = data.deadlines_to_highlight || (state.currentAnalysis && state.currentAnalysis.deadlines_to_highlight) || [];
      appendHighlightedText(aDiv, data.answer, chatDeadlines);

      if (data.is_decision_request && data.professional_guidance_note) {
        const note = document.createElement("div");
        note.className = "alert alert-warning";
        note.style.marginTop = "0.6rem";
        note.style.marginBottom = "0.3rem";
        note.textContent = data.professional_guidance_note;
        bubble.appendChild(note);
      }

      if (data.citations && data.citations.length) {
        data.citations.forEach((cit) => {
          const citWrap = document.createElement("div");
          citWrap.style.marginTop = "0.5rem";

          const row = document.createElement("div");
          row.style.display = "flex";
          row.style.flexWrap = "wrap";
          row.style.gap = "0.45rem";
          row.appendChild(createVerifiedBadge(Boolean(cit.verified)));
          row.appendChild(createCitationButton(cit.page, cit.line_ids));
          citWrap.appendChild(row);

          if (cit.quote) {
            const qb = document.createElement("div");
            qb.className = "quote-box";
            qb.textContent = `"${cit.quote}"`;
            citWrap.appendChild(qb);
          }
          bubble.appendChild(citWrap);
        });
      }
    } catch (_err) {
      aDiv.textContent = "Network error while asking question. Please try again.";
      aDiv.style.color = "var(--color-error)";
    } finally {
      state.isAsking = false;
      el.chatSubmitBtn.disabled = state.documentExpired;
    }
  }

  async function deleteCurrentDocument() {
    if (speechController) speechController.stop();
    if (!state.currentDocument) {
      showView("landing");
      return;
    }
    const docId = state.currentDocument.document_id;
    try {
      await fetch(`/api/document/${encodeURIComponent(docId)}`, {
        method: "DELETE",
      });
    } catch (_err) {
      // Proceed with client-side cleanup regardless
    }
    state.currentDocument = null;
    state.currentAnalysis = null;
    state.documentExpired = false;
    state.clientTranslationCache = {};
    state.selectedFiles = [];
    state.checklistCompleted = {};
    el.fileInput.value = "";
    el.cameraInput.value = "";
    el.filePreviewBox.classList.add("hidden");
    el.pastedTextArea.value = "";
    el.suggestedQuestions.replaceChildren();
    el.chatMessages.replaceChildren();
    showView("upload");
    showToast("Document deleted from session memory");
  }

  async function runComparison({ useSample = false } = {}) {
    showAlert(el.compareErrorBox, "");
    const formData = new FormData();
    formData.append("language", state.language);

    if (useSample) {
      formData.append("use_sample_comparison", "true");
    } else {
      const oldFile = el.compareOldInput.files[0];
      const newFile = el.compareNewInput.files[0];
      if (!oldFile || !newFile) {
        showAlert(el.compareErrorBox, "Please select both an earlier version and a revised version.");
        return;
      }
      formData.append("old_file", oldFile);
      formData.append("new_file", newFile);
    }

    el.runCompareBtn.disabled = true;
    el.compareSampleBtn.disabled = true;
    el.compareResultsBox.replaceChildren();
    const loadingNote = document.createElement("div");
    loadingNote.className = "alert alert-info";
    loadingNote.textContent = "Comparing both document versions...";
    el.compareResultsBox.appendChild(loadingNote);
    el.compareResultsBox.classList.remove("hidden");

    try {
      const resp = await fetch("/api/compare", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json();
      if (!resp.ok) {
        el.compareResultsBox.classList.add("hidden");
        showAlert(el.compareErrorBox, data.error || "Comparison failed.");
        return;
      }
      renderComparisonResults(data);
    } catch (_err) {
      el.compareResultsBox.classList.add("hidden");
      showAlert(el.compareErrorBox, "Network error while comparing documents.");
    } finally {
      el.runCompareBtn.disabled = false;
      el.compareSampleBtn.disabled = false;
    }
  }

  function renderComparisonResults(data) {
    el.compareResultsBox.replaceChildren();

    const sumCard = document.createElement("div");
    sumCard.className = "card";
    sumCard.style.marginBottom = "1rem";
    const sumTitle = document.createElement("strong");
    sumTitle.textContent = `Comparison: ${data.old_filename} vs ${data.new_filename}`;
    const sumText = document.createElement("p");
    sumText.style.margin = "0.4rem 0 0";
    sumText.textContent = data.summary;
    sumCard.appendChild(sumTitle);
    sumCard.appendChild(sumText);
    el.compareResultsBox.appendChild(sumCard);

    if (!data.changes || !data.changes.length) {
      const noDiff = document.createElement("p");
      noDiff.textContent = "No substantive changes were found between the two versions.";
      el.compareResultsBox.appendChild(noDiff);
    } else {
      data.changes.forEach((ch) => {
        const card = document.createElement("div");
        card.className = "card";
        card.style.marginBottom = "0.85rem";

        const header = document.createElement("div");
        header.className = "fact-header";
        const title = document.createElement("strong");
        title.textContent = ch.title;
        const badge = document.createElement("span");
        badge.className = "badge badge-concern";
        badge.textContent = ch.change_type.replace(/_/g, " ");
        header.appendChild(title);
        header.appendChild(badge);
        card.appendChild(header);

        const exp = document.createElement("p");
        exp.textContent = ch.explanation;
        card.appendChild(exp);

        const cols = document.createElement("div");
        cols.className = "compare-grid";

        const oldBox = document.createElement("div");
        oldBox.className = "quote-box";
        oldBox.textContent = `${data.old_filename}${ch.old_page ? ` (Page ${ch.old_page})` : ""}: ${ch.old_quote || ch.old_value || "Not present"}`;
        if (ch.old_verified) {
          oldBox.appendChild(document.createTextNode(" "));
          oldBox.appendChild(createVerifiedBadge(true));
        }

        const newBox = document.createElement("div");
        newBox.className = "quote-box";
        newBox.textContent = `${data.new_filename}${ch.new_page ? ` (Page ${ch.new_page})` : ""}: ${ch.new_quote || ch.new_value || "Removed"}`;
        if (ch.new_verified) {
          newBox.appendChild(document.createTextNode(" "));
          newBox.appendChild(createVerifiedBadge(true));
        }

        cols.appendChild(oldBox);
        cols.appendChild(newBox);
        card.appendChild(cols);
        el.compareResultsBox.appendChild(card);
      });
    }

    el.compareResultsBox.classList.remove("hidden");
  }

  // Initialize Speech Controller
  const speechController = window.SamjhoSpeech
    ? new window.SamjhoSpeech({
        playBtn: document.getElementById("speechPlayBtn"),
        pauseBtn: document.getElementById("speechPauseBtn"),
        resumeBtn: document.getElementById("speechResumeBtn"),
        stopBtn: document.getElementById("speechStopBtn"),
        rateSelect: document.getElementById("speechRateSelect"),
        statusMsg: document.getElementById("speechStatusMsg"),
        waveform: document.getElementById("speechWaveform"),
        langPill: document.getElementById("speechLangPill"),
        getTextAndLang: () => {
          const a = state.currentAnalysis;
          if (!a) return { text: "", language: state.language };
          const parts = [a.summary];
          (a.concerns || []).forEach((c) => parts.push(`${c.title}. ${c.reason}`));
          return { text: parts.join(" "), language: state.language };
        },
      })
    : null;

  // Accessibility & Theme Event Bindings
  if (el.fontDecreaseBtn) {
    el.fontDecreaseBtn.addEventListener("click", () => {
      const idx = FONT_SCALES.indexOf(state.fontScale);
      if (idx > 0) applyFontScale(FONT_SCALES[idx - 1]);
    });
  }
  if (el.fontIncreaseBtn) {
    el.fontIncreaseBtn.addEventListener("click", () => {
      const idx = FONT_SCALES.indexOf(state.fontScale);
      if (idx >= 0 && idx < FONT_SCALES.length - 1) applyFontScale(FONT_SCALES[idx + 1]);
    });
  }
  if (el.themeToggleBtn) {
    el.themeToggleBtn.addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });
  }
  if (el.mobileMenuBtn && el.mobileDrawer) {
    el.mobileMenuBtn.addEventListener("click", () => {
      const isOpen = el.mobileDrawer.classList.toggle("open");
      el.mobileMenuBtn.setAttribute("aria-expanded", String(isOpen));
    });
    el.mobileDrawer.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        el.mobileDrawer.classList.remove("open");
        el.mobileMenuBtn.setAttribute("aria-expanded", "false");
      });
    });
  }
  if (el.mobileCompareBtn) {
    el.mobileCompareBtn.addEventListener("click", () => showView("compare"));
  }

  // Navigation & Action Event Bindings
  el.brandHomeBtn.addEventListener("click", (e) => {
    e.preventDefault();
    showView(state.currentDocument ? "results" : "landing");
  });

  el.navGetStartedBtn.addEventListener("click", () => showView("upload"));
  el.heroUploadBtn.addEventListener("click", () => showView("upload"));
  el.backToLandingBtn.addEventListener("click", () => showView("landing"));
  el.navCompareBtn.addEventListener("click", () => showView("compare"));
  el.openCompareFromResultsBtn.addEventListener("click", () => showView("compare"));
  el.closeCompareBtn.addEventListener("click", () => {
    showView(state.currentDocument ? "results" : "landing");
  });

  el.heroSampleBtn.addEventListener("click", () => runAnalysisRequest({ useSample: true }));
  el.uploadSampleBtn.addEventListener("click", () => runAnalysisRequest({ useSample: true }));

  el.globalLangSelect.addEventListener("change", (e) =>
    handleLanguageOrSimpleModeChange(e.target.value, state.simpleMode)
  );
  el.uploadLangSelect.addEventListener("change", (e) =>
    handleLanguageOrSimpleModeChange(e.target.value, state.simpleMode)
  );
  el.resultsLangSelect.addEventListener("change", (e) =>
    handleLanguageOrSimpleModeChange(e.target.value, state.simpleMode)
  );
  el.simpleModeToggle.addEventListener("change", (e) =>
    handleLanguageOrSimpleModeChange(state.language, e.target.checked)
  );

  if (el.toggleSourcePanelBtn) {
    el.toggleSourcePanelBtn.addEventListener("click", () => {
      state.sourceCollapsed = !state.sourceCollapsed;
      el.resultsGrid.classList.toggle("source-collapsed", state.sourceCollapsed);
      el.toggleSourceLabel.textContent = state.sourceCollapsed ? t("show_orig") : t("hide_orig");
      el.toggleSourcePanelBtn.setAttribute("aria-expanded", String(!state.sourceCollapsed));
    });
  }

  // Landing-page demonstration card language buttons (static, instant, zero API calls)
  function updateLandingDemoCard(lang) {
    const data = DEMO_CARD_TRANSLATIONS[lang] || DEMO_CARD_TRANSLATIONS.en;
    document.querySelectorAll("[data-demo-lang]").forEach((btn) => {
      const isMatch = btn.getAttribute("data-demo-lang") === lang;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-pressed", String(isMatch));
    });
    const verifiedEl = document.getElementById("demoVerifiedLabel");
    const origEl = document.getElementById("demoOrigLabel");
    const titleEl = document.getElementById("demoExplainedTitle");
    const bodyEl = document.getElementById("demoExplainedBody");
    const concernEl = document.getElementById("demoConcernBadge");
    if (verifiedEl) verifiedEl.textContent = data.verified;
    if (origEl) origEl.textContent = data.origLabel;
    if (titleEl) titleEl.textContent = data.title;
    if (concernEl) concernEl.textContent = data.concern;
    if (bodyEl) {
      bodyEl.replaceChildren();
      bodyEl.appendChild(document.createTextNode(data.beforeDeadline));
      const dl = document.createElement("span");
      dl.className = "deadline-highlight";
      dl.textContent = data.deadline;
      bodyEl.appendChild(dl);
      bodyEl.appendChild(document.createTextNode(data.afterDeadline));
    }
  }

  document.querySelectorAll("[data-demo-lang]").forEach((btn) => {
    btn.addEventListener("click", () => {
      updateLandingDemoCard(btn.getAttribute("data-demo-lang"));
    });
  });

  el.tabFileBtn.addEventListener("click", () => {
    state.inputMode = "file";
    el.tabFileBtn.classList.add("active");
    el.tabPasteBtn.classList.remove("active");
    el.fileUploadPanel.classList.remove("hidden");
    el.pasteTextPanel.classList.add("hidden");
  });

  el.tabPasteBtn.addEventListener("click", () => {
    state.inputMode = "paste";
    el.tabPasteBtn.classList.add("active");
    el.tabFileBtn.classList.remove("active");
    el.pasteTextPanel.classList.remove("hidden");
    el.fileUploadPanel.classList.add("hidden");
  });

  el.chooseFilesBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    el.fileInput.click();
  });
  el.cameraCaptureBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    el.cameraInput.click();
  });
  el.dropzone.addEventListener("click", () => el.fileInput.click());
  el.dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el.fileInput.click();
    }
  });
  el.dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    el.dropzone.classList.add("drag-over");
  });
  el.dropzone.addEventListener("dragleave", () => el.dropzone.classList.remove("drag-over"));
  el.dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    el.dropzone.classList.remove("drag-over");
    if (e.dataTransfer && e.dataTransfer.files) {
      setSelectedFiles(e.dataTransfer.files);
    }
  });

  el.fileInput.addEventListener("change", (e) => setSelectedFiles(e.target.files));
  el.cameraInput.addEventListener("change", (e) => setSelectedFiles(e.target.files));
  el.clearFilesBtn.addEventListener("click", () => {
    el.fileInput.value = "";
    el.cameraInput.value = "";
    setSelectedFiles([]);
  });

  el.analyzeBtn.addEventListener("click", () => runAnalysisRequest({ useSample: false }));
  el.deleteDocBtn.addEventListener("click", deleteCurrentDocument);

  el.prevPageBtn.addEventListener("click", () => {
    if (state.currentPage > 1) {
      state.currentPage -= 1;
      state.highlightedLineIds = [];
      renderSourceViewer();
    }
  });
  el.nextPageBtn.addEventListener("click", () => {
    if (state.currentDocument && state.currentPage < state.currentDocument.page_count) {
      state.currentPage += 1;
      state.highlightedLineIds = [];
      renderSourceViewer();
    }
  });

  el.resetChecklistBtn.addEventListener("click", () => {
    state.checklistCompleted = {};
    if (state.currentAnalysis) {
      renderChecklist(state.currentAnalysis);
      showToast("Checklist reset");
    }
  });

  el.chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    submitQuestion(el.chatInput.value);
  });

  el.runCompareBtn.addEventListener("click", () => runComparison({ useSample: false }));
  el.compareSampleBtn.addEventListener("click", () => runComparison({ useSample: true }));

  initTheme();
  initFontScale();
  applyInterfaceTranslations();
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
})();
