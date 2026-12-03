"""The answer card in 12 Indian languages.

Same facts, same layout, same numbers as dataset.answer(); only the fixed sentences change. Brand
names, compositions, Jan Aushadhi product names, prices and the NPPA helpline stay as they are.
Hindi reuses dataset.py's constants, so answer_in(lines, "hi") == dataset.answer(lines) exactly.

Translations other than Hindi and English are machine-assisted and back-translation checked (see
release/CARD_TRANSLATIONS_REVIEW.md); REVIEWED lists the languages a native speaker has checked.
"""

from __future__ import annotations

from .dataset import COMPLAINT, DOSE_HI, FORM_HI, RELEASE_HI, SAFETY, UNIT_HI, Line, composition_text
from .engine import GENERIC_NOT_CHEAPER, MATCH

REVIEWED = {"hi", "en"}
HELPLINE = "1800-111-255"

HI = {
    "title": "दवा जाँच — DawaSaathi",
    "unknown": "❓ यह दवा हमारे डेटा में नहीं मिली, इसलिए जाँच नहीं हो सकी। फ़ार्मासिस्ट से साल्ट का नाम पूछें।",
    "match": "✅ जन औषधि में बिल्कुल यही दवा मिलती है: {name} (कोड {code})",
    "prices": "{label}: ₹{paid}/{unit} | जन औषधि: ₹{generic}/{unit}",
    "saving": "{dose} के हिसाब से महीने की बचत: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ जन औषधि में यही दवा है ({name}), पर वह सस्ती नहीं है: ₹{generic} बनाम ₹{paid}/{unit}।",
    "no_match": "❌ जन औषधि में बिल्कुल यही दवा (यही साल्ट, ताक़त और रूप) नहीं मिली। मिलती-जुलती दवा न लें — फ़ार्मासिस्ट से पूछें।",
    "overcharge": "⚠️ ज़्यादा कीमत: इसकी अधिकतम कानूनी कीमत ₹{max}/{unit} है (NPPA सीमा + GST), पर आपसे ₹{paid}/{unit} लिए गए।",
    "complaint": COMPLAINT,
    "total": "कुल मासिक बचत: ₹{month} | सालाना: ₹{year}",
    "safety": SAFETY,
    "paid": "आपकी कीमत", "market": "बाज़ार कीमत",
    "unit": UNIT_HI, "form": FORM_HI, "release": RELEASE_HI, "dose": DOSE_HI,
    "dose_assumed": "रोज़ एक गोली मानकर (बिल में खुराक नहीं लिखी)",
}

EN = {
    "title": "Medicine check — DawaSaathi",
    "unknown": "❓ This medicine is not in our data, so it could not be checked. Ask the pharmacist for its salt name.",
    "match": "✅ Jan Aushadhi sells exactly this medicine: {name} (code {code})",
    "prices": "{label}: ₹{paid}/{unit} | Jan Aushadhi: ₹{generic}/{unit}",
    "saving": "Monthly saving at {dose}: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ Jan Aushadhi has this medicine ({name}), but it is not cheaper: ₹{generic} vs ₹{paid}/{unit}.",
    "no_match": "❌ Jan Aushadhi does not have exactly this medicine (same salt, strength and form). Do not take a similar one — ask your pharmacist.",
    "overcharge": "⚠️ Overcharged: the legal maximum is ₹{max}/{unit} (NPPA ceiling + GST), but you paid ₹{paid}/{unit}.",
    "complaint": f"Complaint: Pharma Jan Samadhan (NPPA), toll-free {HELPLINE}",
    "total": "Total monthly saving: ₹{month} | yearly: ₹{year}",
    "safety": "Note: ask your doctor or pharmacist before changing any medicine. This is information, not medical advice.",
    "paid": "Your price", "market": "Market price",
    "unit": {"tablet": "tablet", "capsule": "capsule"}, "form": {"tablet": "tablet", "capsule": "capsule"},
    "release": {"IR": "", "MR": "slow-release", "EC": "gastro-resistant", "DT": "dispersible", "ODT": "mouth-dissolving", "CHEW": "chewable"},
    "dose": {1: "once a day", 2: "twice a day", 3: "three times a day", 4: "four times a day"},
    "dose_assumed": "one tablet a day (assumed: the bill gives no dose)",
}

BN = {
    "title": "ওষুধ যাচাই — DawaSaathi",
    "unknown": "❓ এই ওষুধটি আমাদের তথ্যে নেই, তাই যাচাই করা গেল না। ফার্মাসিস্টের কাছে সল্টের নাম জিজ্ঞেস করুন।",
    "match": "✅ জন ঔষধিতে ঠিক এই ওষুধটি পাওয়া যায়: {name} (কোড {code})",
    "prices": "{label}: ₹{paid}/{unit} | জন ঔষধি: ₹{generic}/{unit}",
    "saving": "{dose} হিসেবে মাসিক সাশ্রয়: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ জন ঔষধিতে এই ওষুধ আছে ({name}), কিন্তু সেটি সস্তা নয়: ₹{generic} বনাম ₹{paid}/{unit}।",
    "no_match": "❌ জন ঔষধিতে ঠিক এই ওষুধ (একই সল্ট, শক্তি ও রূপ) নেই। কাছাকাছি কোনো ওষুধ নেবেন না — ফার্মাসিস্টকে জিজ্ঞেস করুন।",
    "overcharge": "⚠️ বেশি দাম: এর সর্বোচ্চ আইনি দাম ₹{max}/{unit} (NPPA সীমা + GST), কিন্তু আপনার কাছ থেকে ₹{paid}/{unit} নেওয়া হয়েছে।",
    "complaint": f"অভিযোগ: ফার্মা জন সমাধান (NPPA), টোল-ফ্রি {HELPLINE}",
    "total": "মোট মাসিক সাশ্রয়: ₹{month} | বার্ষিক: ₹{year}",
    "safety": "মনে রাখবেন: ওষুধ বদলানোর আগে অবশ্যই ডাক্তার বা ফার্মাসিস্টকে জিজ্ঞেস করুন। এটি তথ্য, চিকিৎসা পরামর্শ নয়।",
    "paid": "আপনার দাম", "market": "বাজার দাম",
    "unit": {"tablet": "ট্যাবলেট", "capsule": "ক্যাপসুল"}, "form": {"tablet": "ট্যাবলেট", "capsule": "ক্যাপসুল"},
    "release": {"IR": "", "MR": "ধীরে মিশে যাওয়া", "EC": "গ্যাস্ট্রো-রেজিস্ট্যান্ট", "DT": "দ্রবণীয়", "ODT": "মুখে মিশে যাওয়া", "CHEW": "চিবিয়ে খাওয়ার"},
    "dose": {1: "দিনে একবার", 2: "দিনে দুবার", 3: "দিনে তিনবার", 4: "দিনে চারবার"},
    "dose_assumed": "দিনে একটি ট্যাবলেট ধরে (বিলে মাত্রা লেখা নেই)",
}

MR = {
    "title": "औषध तपासणी — DawaSaathi",
    "unknown": "❓ हे औषध आमच्या माहितीत नाही, त्यामुळे तपासता आले नाही. फार्मासिस्टकडे सॉल्टचे नाव विचारा.",
    "match": "✅ जन औषधीमध्ये नेमके हेच औषध मिळते: {name} (कोड {code})",
    "prices": "{label}: ₹{paid}/{unit} | जन औषधी: ₹{generic}/{unit}",
    "saving": "{dose} या हिशोबाने महिन्याची बचत: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ जन औषधीमध्ये हे औषध आहे ({name}), पण ते स्वस्त नाही: ₹{generic} विरुद्ध ₹{paid}/{unit}.",
    "no_match": "❌ जन औषधीमध्ये नेमके हेच औषध (तोच सॉल्ट, ताकद आणि प्रकार) नाही. मिळतेजुळते औषध घेऊ नका — फार्मासिस्टला विचारा.",
    "overcharge": "⚠️ जास्त किंमत: याची कमाल कायदेशीर किंमत ₹{max}/{unit} आहे (NPPA मर्यादा + GST), पण तुमच्याकडून ₹{paid}/{unit} घेतले.",
    "complaint": f"तक्रार: फार्मा जन समाधान (NPPA), टोल-फ्री {HELPLINE}",
    "total": "एकूण मासिक बचत: ₹{month} | वार्षिक: ₹{year}",
    "safety": "लक्षात ठेवा: औषध बदलण्यापूर्वी डॉक्टर किंवा फार्मासिस्टला नक्की विचारा. ही माहिती आहे, वैद्यकीय सल्ला नाही.",
    "paid": "तुमची किंमत", "market": "बाजारभाव",
    "unit": {"tablet": "गोळी", "capsule": "कॅप्सूल"}, "form": {"tablet": "गोळी", "capsule": "कॅप्सूल"},
    "release": {"IR": "", "MR": "हळूहळू विरघळणारी", "EC": "गॅस्ट्रो-रेझिस्टंट", "DT": "विरघळणारी", "ODT": "तोंडात विरघळणारी", "CHEW": "चघळण्याची"},
    "dose": {1: "दिवसातून एकदा", 2: "दिवसातून दोनदा", 3: "दिवसातून तीनदा", 4: "दिवसातून चार वेळा"},
    "dose_assumed": "दिवसाला एक गोळी धरून (बिलात डोस लिहिलेला नाही)",
}

TE = {
    "title": "మందుల తనిఖీ — DawaSaathi",
    "unknown": "❓ ఈ మందు మా సమాచారంలో లేదు, అందుకే తనిఖీ చేయలేకపోయాం. ఫార్మసిస్ట్‌ని సాల్ట్ పేరు అడగండి.",
    "match": "✅ జన ఔషధిలో సరిగ్గా ఇదే మందు దొరుకుతుంది: {name} (కోడ్ {code})",
    "prices": "{label}: ₹{paid}/{unit} | జన ఔషధి: ₹{generic}/{unit}",
    "saving": "{dose} లెక్కన నెలవారీ ఆదా: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ జన ఔషధిలో ఈ మందు ఉంది ({name}), కానీ అది చౌక కాదు: ₹{generic} vs ₹{paid}/{unit}.",
    "no_match": "❌ జన ఔషధిలో సరిగ్గా ఇదే మందు (అదే సాల్ట్, బలం, రూపం) లేదు. దగ్గరి మందు తీసుకోకండి — ఫార్మసిస్ట్‌ని అడగండి.",
    "overcharge": "⚠️ ఎక్కువ ధర: దీని గరిష్ఠ చట్టబద్ధ ధర ₹{max}/{unit} (NPPA పరిమితి + GST), కానీ మీ నుంచి ₹{paid}/{unit} తీసుకున్నారు.",
    "complaint": f"ఫిర్యాదు: ఫార్మా జన సమాధాన్ (NPPA), టోల్-ఫ్రీ {HELPLINE}",
    "total": "మొత్తం నెలవారీ ఆదా: ₹{month} | సంవత్సరానికి: ₹{year}",
    "safety": "గమనిక: మందు మార్చే ముందు తప్పకుండా డాక్టర్ లేదా ఫార్మసిస్ట్‌ని అడగండి. ఇది సమాచారం మాత్రమే, వైద్య సలహా కాదు.",
    "paid": "మీ ధర", "market": "మార్కెట్ ధర",
    "unit": {"tablet": "మాత్ర", "capsule": "క్యాప్సూల్"}, "form": {"tablet": "మాత్ర", "capsule": "క్యాప్సూల్"},
    "release": {"IR": "", "MR": "నెమ్మదిగా కరిగే", "EC": "గ్యాస్ట్రో-రెసిస్టెంట్", "DT": "కరిగే", "ODT": "నోటిలో కరిగే", "CHEW": "నమిలే"},
    "dose": {1: "రోజుకు ఒకసారి", 2: "రోజుకు రెండుసార్లు", 3: "రోజుకు మూడుసార్లు", 4: "రోజుకు నాలుగుసార్లు"},
    "dose_assumed": "రోజుకు ఒక మాత్ర అనుకొని (బిల్లులో మోతాదు లేదు)",
}

TA = {
    "title": "மருந்து சரிபார்ப்பு — DawaSaathi",
    "unknown": "❓ இந்த மருந்து எங்கள் தரவில் இல்லை, அதனால் சரிபார்க்க முடியவில்லை. மருந்தாளரிடம் இதன் சால்ட் (salt) பெயரைக் கேளுங்கள்.",
    "match": "✅ ஜன் ஔஷதியில் இதே மருந்து கிடைக்கிறது: {name} (குறியீடு {code})",
    "prices": "{label}: ₹{paid}/{unit} | ஜன் ஔஷதி: ₹{generic}/{unit}",
    "saving": "{dose} என்ற கணக்கில் மாத சேமிப்பு: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ ஜன் ஔஷதியில் இந்த மருந்து உள்ளது ({name}), ஆனால் அது மலிவானது அல்ல: ₹{generic} vs ₹{paid}/{unit}.",
    "no_match": "❌ ஜன் ஔஷதியில் இதே மருந்து (அதே சால்ட், அதே அளவு, அதே வடிவம்) இல்லை. ஒத்த மருந்தை எடுக்காதீர்கள் — மருந்தாளரிடம் கேளுங்கள்.",
    "overcharge": "⚠️ அதிக விலை: இதன் அதிகபட்ச சட்டப்பூர்வ விலை ₹{max}/{unit} (NPPA வரம்பு + GST), ஆனால் உங்களிடம் ₹{paid}/{unit} வசூலிக்கப்பட்டது.",
    "complaint": f"புகார்: ஃபார்மா ஜன் சமாதான் (NPPA), கட்டணமில்லா எண் {HELPLINE}",
    "total": "மொத்த மாத சேமிப்பு: ₹{month} | ஆண்டுக்கு: ₹{year}",
    "safety": "கவனிக்கவும்: மருந்தை மாற்றுவதற்கு முன் மருத்துவர் அல்லது மருந்தாளரிடம் கட்டாயம் கேளுங்கள். இது தகவல் மட்டுமே, மருத்துவ ஆலோசனை அல்ல.",
    "paid": "உங்கள் விலை", "market": "சந்தை விலை",
    "unit": {"tablet": "மாத்திரை", "capsule": "கேப்ஸ்யூல்"}, "form": {"tablet": "மாத்திரை", "capsule": "கேப்ஸ்யூல்"},
    "release": {"IR": "", "MR": "மெதுவாக கரையும்", "EC": "கேஸ்ட்ரோ-ரெசிஸ்டன்ட்", "DT": "கரையும்", "ODT": "வாயில் கரையும்", "CHEW": "மெல்லக்கூடிய"},
    "dose": {1: "தினமும் ஒருமுறை", 2: "தினமும் இருமுறை", 3: "தினமும் மூன்று முறை", 4: "தினமும் நான்கு முறை"},
    "dose_assumed": "தினமும் ஒரு மாத்திரை என்று கொண்டு (பில்லில் அளவு இல்லை)",
}

GU = {
    "title": "દવા તપાસ — DawaSaathi",
    "unknown": "❓ આ દવા અમારા ડેટામાં નથી, તેથી તપાસી શકાઈ નથી. ફાર્માસિસ્ટને સોલ્ટનું નામ પૂછો.",
    "match": "✅ જન ઔષધિમાં બરાબર આ જ દવા મળે છે: {name} (કોડ {code})",
    "prices": "{label}: ₹{paid}/{unit} | જન ઔષધિ: ₹{generic}/{unit}",
    "saving": "{dose} પ્રમાણે મહિનાની બચત: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ જન ઔષધિમાં આ દવા છે ({name}), પણ તે સસ્તી નથી: ₹{generic} વિરુદ્ધ ₹{paid}/{unit}.",
    "no_match": "❌ જન ઔષધિમાં બરાબર આ જ દવા (એ જ સોલ્ટ, શક્તિ અને સ્વરૂપ) નથી. મળતી આવતી દવા ન લો — ફાર્માસિસ્ટને પૂછો.",
    "overcharge": "⚠️ વધુ કિંમત: તેની મહત્તમ કાયદેસર કિંમત ₹{max}/{unit} છે (NPPA મર્યાદા + GST), પણ તમારી પાસેથી ₹{paid}/{unit} લેવાયા.",
    "complaint": f"ફરિયાદ: ફાર્મા જન સમાધાન (NPPA), ટોલ-ફ્રી {HELPLINE}",
    "total": "કુલ માસિક બચત: ₹{month} | વાર્ષિક: ₹{year}",
    "safety": "ધ્યાન રાખો: દવા બદલતા પહેલા ડૉક્ટર અથવા ફાર્માસિસ્ટને જરૂર પૂછો. આ માહિતી છે, તબીબી સલાહ નથી.",
    "paid": "તમારી કિંમત", "market": "બજાર કિંમત",
    "unit": {"tablet": "ગોળી", "capsule": "કેપ્સ્યુલ"}, "form": {"tablet": "ગોળી", "capsule": "કેપ્સ્યુલ"},
    "release": {"IR": "", "MR": "ધીમે ઓગળતી", "EC": "ગેસ્ટ્રો-રેઝિસ્ટન્ટ", "DT": "ઓગળતી", "ODT": "મોંમાં ઓગળતી", "CHEW": "ચાવવાની"},
    "dose": {1: "દિવસમાં એક વાર", 2: "દિવસમાં બે વાર", 3: "દિવસમાં ત્રણ વાર", 4: "દિવસમાં ચાર વાર"},
    "dose_assumed": "દિવસની એક ગોળી માનીને (બિલમાં ડોઝ લખેલો નથી)",
}

KN = {
    "title": "ಔಷಧ ಪರಿಶೀಲನೆ — DawaSaathi",
    "unknown": "❓ ಈ ಔಷಧ ನಮ್ಮ ಮಾಹಿತಿಯಲ್ಲಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ. ಫಾರ್ಮಸಿಸ್ಟ್ ಬಳಿ ಸಾಲ್ಟ್ ಹೆಸರು ಕೇಳಿ.",
    "match": "✅ ಜನ ಔಷಧಿಯಲ್ಲಿ ಇದೇ ಔಷಧ ಸಿಗುತ್ತದೆ: {name} (ಕೋಡ್ {code})",
    "prices": "{label}: ₹{paid}/{unit} | ಜನ ಔಷಧಿ: ₹{generic}/{unit}",
    "saving": "{dose} ಲೆಕ್ಕದಲ್ಲಿ ತಿಂಗಳ ಉಳಿತಾಯ: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ ಜನ ಔಷಧಿಯಲ್ಲಿ ಈ ಔಷಧ ಇದೆ ({name}), ಆದರೆ ಅದು ಅಗ್ಗವಲ್ಲ: ₹{generic} vs ₹{paid}/{unit}.",
    "no_match": "❌ ಜನ ಔಷಧಿಯಲ್ಲಿ ಇದೇ ಔಷಧ (ಅದೇ ಸಾಲ್ಟ್, ಶಕ್ತಿ ಮತ್ತು ರೂಪ) ಇಲ್ಲ. ಹೋಲುವ ಔಷಧ ತೆಗೆದುಕೊಳ್ಳಬೇಡಿ — ಫಾರ್ಮಸಿಸ್ಟ್ ಕೇಳಿ.",
    "overcharge": "⚠️ ಹೆಚ್ಚು ಬೆಲೆ: ಇದರ ಗರಿಷ್ಠ ಕಾನೂನುಬದ್ಧ ಬೆಲೆ ₹{max}/{unit} (NPPA ಮಿತಿ + GST), ಆದರೆ ನಿಮ್ಮಿಂದ ₹{paid}/{unit} ಪಡೆಯಲಾಗಿದೆ.",
    "complaint": f"ದೂರು: ಫಾರ್ಮಾ ಜನ ಸಮಾಧಾನ (NPPA), ಟೋಲ್-ಫ್ರೀ {HELPLINE}",
    "total": "ಒಟ್ಟು ತಿಂಗಳ ಉಳಿತಾಯ: ₹{month} | ವರ್ಷಕ್ಕೆ: ₹{year}",
    "safety": "ಗಮನಿಸಿ: ಔಷಧ ಬದಲಾಯಿಸುವ ಮೊದಲು ವೈದ್ಯರು ಅಥವಾ ಫಾರ್ಮಸಿಸ್ಟ್ ಅವರನ್ನು ಖಂಡಿತ ಕೇಳಿ. ಇದು ಮಾಹಿತಿ, ವೈದ್ಯಕೀಯ ಸಲಹೆ ಅಲ್ಲ.",
    "paid": "ನಿಮ್ಮ ಬೆಲೆ", "market": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ",
    "unit": {"tablet": "ಮಾತ್ರೆ", "capsule": "ಕ್ಯಾಪ್ಸೂಲ್"}, "form": {"tablet": "ಮಾತ್ರೆ", "capsule": "ಕ್ಯಾಪ್ಸೂಲ್"},
    "release": {"IR": "", "MR": "ನಿಧಾನವಾಗಿ ಕರಗುವ", "EC": "ಗ್ಯಾಸ್ಟ್ರೋ-ರೆಸಿಸ್ಟೆಂಟ್", "DT": "ಕರಗುವ", "ODT": "ಬಾಯಲ್ಲಿ ಕರಗುವ", "CHEW": "ಅಗಿಯುವ"},
    "dose": {1: "ದಿನಕ್ಕೆ ಒಮ್ಮೆ", 2: "ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ", 3: "ದಿನಕ್ಕೆ ಮೂರು ಬಾರಿ", 4: "ದಿನಕ್ಕೆ ನಾಲ್ಕು ಬಾರಿ"},
    "dose_assumed": "ದಿನಕ್ಕೆ ಒಂದು ಮಾತ್ರೆ ಎಂದು ಭಾವಿಸಿ (ಬಿಲ್‌ನಲ್ಲಿ ಡೋಸ್ ಇಲ್ಲ)",
}

ML = {
    "title": "മരുന്ന് പരിശോധന — DawaSaathi",
    "unknown": "❓ ഈ മരുന്ന് ഞങ്ങളുടെ വിവരങ്ങളിൽ ഇല്ല, അതിനാൽ പരിശോധിക്കാനായില്ല. ഫാർമസിസ്റ്റിനോട് സോൾട്ടിന്റെ പേര് ചോദിക്കുക.",
    "match": "✅ ജൻ ഔഷധിയിൽ ഇതേ മരുന്ന് ലഭ്യമാണ്: {name} (കോഡ് {code})",
    "prices": "{label}: ₹{paid}/{unit} | ജൻ ഔഷധി: ₹{generic}/{unit}",
    "saving": "{dose} എന്ന കണക്കിൽ മാസ ലാഭം: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ ജൻ ഔഷധിയിൽ ഈ മരുന്ന് ഉണ്ട് ({name}), പക്ഷേ അത് വില കുറഞ്ഞതല്ല: ₹{generic} vs ₹{paid}/{unit}.",
    "no_match": "❌ ജൻ ഔഷധിയിൽ ഇതേ മരുന്ന് (ഒരേ സോൾട്ട്, ശക്തി, രൂപം) ഇല്ല. സമാനമായ മരുന്ന് എടുക്കരുത് — ഫാർമസിസ്റ്റിനോട് ചോദിക്കുക.",
    "overcharge": "⚠️ അധിക വില: ഇതിന്റെ പരമാവധി നിയമപരമായ വില ₹{max}/{unit} ആണ് (NPPA പരിധി + GST), പക്ഷേ നിങ്ങളിൽ നിന്ന് ₹{paid}/{unit} ഈടാക്കി.",
    "complaint": f"പരാതി: ഫാർമ ജൻ സമാധാൻ (NPPA), ടോൾ-ഫ്രീ {HELPLINE}",
    "total": "ആകെ മാസ ലാഭം: ₹{month} | വാർഷികം: ₹{year}",
    "safety": "ശ്രദ്ധിക്കുക: മരുന്ന് മാറ്റുന്നതിന് മുമ്പ് ഡോക്ടറോടോ ഫാർമസിസ്റ്റിനോടോ നിർബന്ധമായും ചോദിക്കുക. ഇത് വിവരം മാത്രമാണ്, വൈദ്യോപദേശമല്ല.",
    "paid": "നിങ്ങളുടെ വില", "market": "വിപണി വില",
    "unit": {"tablet": "ഗുളിക", "capsule": "ക്യാപ്സ്യൂൾ"}, "form": {"tablet": "ഗുളിക", "capsule": "ക്യാപ്സ്യൂൾ"},
    "release": {"IR": "", "MR": "പതുക്കെ അലിയുന്ന", "EC": "ഗ്യാസ്ട്രോ-റെസിസ്റ്റന്റ്", "DT": "അലിയുന്ന", "ODT": "വായിൽ അലിയുന്ന", "CHEW": "ചവയ്ക്കാവുന്ന"},
    "dose": {1: "ദിവസം ഒരു തവണ", 2: "ദിവസം രണ്ട് തവണ", 3: "ദിവസം മൂന്ന് തവണ", 4: "ദിവസം നാല് തവണ"},
    "dose_assumed": "ദിവസം ഒരു ഗുളിക എന്ന് കണക്കാക്കി (ബില്ലിൽ ഡോസ് ഇല്ല)",
}

PA = {
    "title": "ਦਵਾਈ ਜਾਂਚ — DawaSaathi",
    "unknown": "❓ ਇਹ ਦਵਾਈ ਸਾਡੇ ਡੇਟਾ ਵਿੱਚ ਨਹੀਂ ਮਿਲੀ, ਇਸ ਲਈ ਜਾਂਚ ਨਹੀਂ ਹੋ ਸਕੀ। ਫਾਰਮਾਸਿਸਟ ਤੋਂ ਸਾਲਟ ਦਾ ਨਾਮ ਪੁੱਛੋ।",
    "match": "✅ ਜਨ ਔਸ਼ਧੀ ਵਿੱਚ ਬਿਲਕੁਲ ਇਹੀ ਦਵਾਈ ਮਿਲਦੀ ਹੈ: {name} (ਕੋਡ {code})",
    "prices": "{label}: ₹{paid}/{unit} | ਜਨ ਔਸ਼ਧੀ: ₹{generic}/{unit}",
    "saving": "{dose} ਦੇ ਹਿਸਾਬ ਨਾਲ ਮਹੀਨੇ ਦੀ ਬੱਚਤ: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ ਜਨ ਔਸ਼ਧੀ ਵਿੱਚ ਇਹ ਦਵਾਈ ਹੈ ({name}), ਪਰ ਇਹ ਸਸਤੀ ਨਹੀਂ: ₹{generic} ਬਨਾਮ ₹{paid}/{unit}।",
    "no_match": "❌ ਜਨ ਔਸ਼ਧੀ ਵਿੱਚ ਬਿਲਕੁਲ ਇਹੀ ਦਵਾਈ (ਉਹੀ ਸਾਲਟ, ਤਾਕਤ ਅਤੇ ਰੂਪ) ਨਹੀਂ ਹੈ। ਮਿਲਦੀ-ਜੁਲਦੀ ਦਵਾਈ ਨਾ ਲਓ — ਫਾਰਮਾਸਿਸਟ ਤੋਂ ਪੁੱਛੋ।",
    "overcharge": "⚠️ ਵੱਧ ਕੀਮਤ: ਇਸ ਦੀ ਵੱਧ ਤੋਂ ਵੱਧ ਕਾਨੂੰਨੀ ਕੀਮਤ ₹{max}/{unit} ਹੈ (NPPA ਸੀਮਾ + GST), ਪਰ ਤੁਹਾਡੇ ਤੋਂ ₹{paid}/{unit} ਲਏ ਗਏ।",
    "complaint": f"ਸ਼ਿਕਾਇਤ: ਫਾਰਮਾ ਜਨ ਸਮਾਧਾਨ (NPPA), ਟੋਲ-ਫ੍ਰੀ {HELPLINE}",
    "total": "ਕੁੱਲ ਮਹੀਨਾਵਾਰ ਬੱਚਤ: ₹{month} | ਸਾਲਾਨਾ: ₹{year}",
    "safety": "ਧਿਆਨ ਦਿਓ: ਦਵਾਈ ਬਦਲਣ ਤੋਂ ਪਹਿਲਾਂ ਡਾਕਟਰ ਜਾਂ ਫਾਰਮਾਸਿਸਟ ਤੋਂ ਜ਼ਰੂਰ ਪੁੱਛੋ। ਇਹ ਜਾਣਕਾਰੀ ਹੈ, ਡਾਕਟਰੀ ਸਲਾਹ ਨਹੀਂ।",
    "paid": "ਤੁਹਾਡੀ ਕੀਮਤ", "market": "ਬਾਜ਼ਾਰੀ ਕੀਮਤ",
    "unit": {"tablet": "ਗੋਲੀ", "capsule": "ਕੈਪਸੂਲ"}, "form": {"tablet": "ਗੋਲੀ", "capsule": "ਕੈਪਸੂਲ"},
    "release": {"IR": "", "MR": "ਹੌਲੀ ਘੁਲਣ ਵਾਲੀ", "EC": "ਗੈਸਟ੍ਰੋ-ਰੈਜ਼ਿਸਟੈਂਟ", "DT": "ਘੁਲਣਸ਼ੀਲ", "ODT": "ਮੂੰਹ ਵਿੱਚ ਘੁਲਣ ਵਾਲੀ", "CHEW": "ਚਬਾਉਣ ਵਾਲੀ"},
    "dose": {1: "ਦਿਨ ਵਿੱਚ ਇੱਕ ਵਾਰ", 2: "ਦਿਨ ਵਿੱਚ ਦੋ ਵਾਰ", 3: "ਦਿਨ ਵਿੱਚ ਤਿੰਨ ਵਾਰ", 4: "ਦਿਨ ਵਿੱਚ ਚਾਰ ਵਾਰ"},
    "dose_assumed": "ਦਿਨ ਦੀ ਇੱਕ ਗੋਲੀ ਮੰਨ ਕੇ (ਬਿੱਲ ਵਿੱਚ ਖੁਰਾਕ ਨਹੀਂ ਲਿਖੀ)",
}

OR = {
    "title": "ଔଷଧ ଯାଞ୍ଚ — DawaSaathi",
    "unknown": "❓ ଏହି ଔଷଧ ଆମ ତଥ୍ୟରେ ନାହିଁ, ତେଣୁ ଯାଞ୍ଚ ହୋଇପାରିଲା ନାହିଁ। ଫାର୍ମାସିଷ୍ଟଙ୍କୁ ସଲ୍ଟର ନାମ ପଚାରନ୍ତୁ।",
    "match": "✅ ଜନ ଔଷଧିରେ ଠିକ୍ ଏହି ଔଷଧ ମିଳେ: {name} (କୋଡ୍ {code})",
    "prices": "{label}: ₹{paid}/{unit} | ଜନ ଔଷଧି: ₹{generic}/{unit}",
    "saving": "{dose} ହିସାବରେ ମାସିକ ସଞ୍ଚୟ: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ ଜନ ଔଷଧିରେ ଏହି ଔଷଧ ଅଛି ({name}), କିନ୍ତୁ ଏହା ଶସ୍ତା ନୁହେଁ: ₹{generic} ବନାମ ₹{paid}/{unit}।",
    "no_match": "❌ ଜନ ଔଷଧିରେ ଠିକ୍ ଏହି ଔଷଧ (ସେହି ସଲ୍ଟ, ଶକ୍ତି ଓ ରୂପ) ନାହିଁ। ସମାନ ଦେଖାଯାଉଥିବା ଔଷଧ ନିଅନ୍ତୁ ନାହିଁ — ଫାର୍ମାସିଷ୍ଟଙ୍କୁ ପଚାରନ୍ତୁ।",
    "overcharge": "⚠️ ଅଧିକ ଦାମ: ଏହାର ସର୍ବାଧିକ ଆଇନଗତ ଦାମ ₹{max}/{unit} (NPPA ସୀମା + GST), କିନ୍ତୁ ଆପଣଙ୍କଠାରୁ ₹{paid}/{unit} ନିଆଯାଇଛି।",
    "complaint": f"ଅଭିଯୋଗ: ଫାର୍ମା ଜନ ସମାଧାନ (NPPA), ଟୋଲ-ଫ୍ରି {HELPLINE}",
    "total": "ମୋଟ ମାସିକ ସଞ୍ଚୟ: ₹{month} | ବାର୍ଷିକ: ₹{year}",
    "safety": "ଧ୍ୟାନ ଦିଅନ୍ତୁ: ଔଷଧ ବଦଳାଇବା ପୂର୍ବରୁ ଡାକ୍ତର କିମ୍ବା ଫାର୍ମାସିଷ୍ଟଙ୍କୁ ନିଶ୍ଚୟ ପଚାରନ୍ତୁ। ଏହା ସୂଚନା, ଚିକିତ୍ସା ପରାମର୍ଶ ନୁହେଁ।",
    "paid": "ଆପଣଙ୍କ ଦାମ", "market": "ବଜାର ଦାମ",
    "unit": {"tablet": "ଟାବଲେଟ୍", "capsule": "କ୍ୟାପସୁଲ୍"}, "form": {"tablet": "ଟାବଲେଟ୍", "capsule": "କ୍ୟାପସୁଲ୍"},
    "release": {"IR": "", "MR": "ଧୀରେ ମିଶୁଥିବା", "EC": "ଗ୍ୟାଷ୍ଟ୍ରୋ-ରେଜିଷ୍ଟାଣ୍ଟ", "DT": "ମିଶିଯାଉଥିବା", "ODT": "ପାଟିରେ ମିଶୁଥିବା", "CHEW": "ଚୋବାଇବା"},
    "dose": {1: "ଦିନକୁ ଥରେ", 2: "ଦିନକୁ ଦୁଇଥର", 3: "ଦିନକୁ ତିନିଥର", 4: "ଦିନକୁ ଚାରିଥର"},
    "dose_assumed": "ଦିନକୁ ଗୋଟିଏ ଟାବଲେଟ୍ ଧରି (ବିଲରେ ମାତ୍ରା ଲେଖା ନାହିଁ)",
}

UR = {
    "title": "دوا کی جانچ — DawaSaathi",
    "unknown": "❓ یہ دوا ہمارے ڈیٹا میں نہیں ملی، اس لیے جانچ نہیں ہو سکی۔ فارماسسٹ سے سالٹ کا نام پوچھیں۔",
    "match": "✅ جن اوشدھی میں بالکل یہی دوا ملتی ہے: {name} (کوڈ {code})",
    "prices": "{label}: ₹{paid}/{unit} | جن اوشدھی: ₹{generic}/{unit}",
    "saving": "{dose} کے حساب سے مہینے کی بچت: ₹{saving} ({percent}%)",
    "not_cheaper": "ℹ️ جن اوشدھی میں یہ دوا ہے ({name})، لیکن یہ سستی نہیں: ₹{generic} بمقابلہ ₹{paid}/{unit}۔",
    "no_match": "❌ جن اوشدھی میں بالکل یہی دوا (وہی سالٹ، طاقت اور شکل) نہیں ہے۔ ملتی جلتی دوا نہ لیں — فارماسسٹ سے پوچھیں۔",
    "overcharge": "⚠️ زیادہ قیمت: اس کی زیادہ سے زیادہ قانونی قیمت ₹{max}/{unit} ہے (NPPA حد + GST)، لیکن آپ سے ₹{paid}/{unit} لیے گئے۔",
    "complaint": f"شکایت: فارما جن سمادھان (NPPA)، ٹول فری {HELPLINE}",
    "total": "کل ماہانہ بچت: ₹{month} | سالانہ: ₹{year}",
    "safety": "دھیان دیں: دوا بدلنے سے پہلے ڈاکٹر یا فارماسسٹ سے ضرور پوچھیں۔ یہ معلومات ہے، طبی مشورہ نہیں۔",
    "paid": "آپ کی قیمت", "market": "بازار کی قیمت",
    "unit": {"tablet": "گولی", "capsule": "کیپسول"}, "form": {"tablet": "گولی", "capsule": "کیپسول"},
    "release": {"IR": "", "MR": "آہستہ گھلنے والی", "EC": "گیسٹرو ریزسٹنٹ", "DT": "گھلنے والی", "ODT": "منہ میں گھلنے والی", "CHEW": "چبانے والی"},
    "dose": {1: "دن میں ایک بار", 2: "دن میں دو بار", 3: "دن میں تین بار", 4: "دن میں چار بار"},
    "dose_assumed": "روزانہ ایک گولی مان کر (بل میں خوراک نہیں لکھی)",
}

STRINGS = {"hi": HI, "en": EN, "bn": BN, "mr": MR, "te": TE, "ta": TA, "gu": GU, "kn": KN, "ml": ML, "pa": PA,
           "or": OR, "ur": UR}
NAMES = {"hi": "हिन्दी", "en": "English", "bn": "বাংলা", "mr": "मराठी", "te": "తెలుగు", "ta": "தமிழ்",
         "gu": "ગુજરાતી", "kn": "ಕನ್ನಡ", "ml": "മലയാളം", "pa": "ਪੰਜਾਬੀ", "or": "ଓଡ଼ିଆ", "ur": "اردو"}


def dose_phrase(line: Line, t: dict) -> str:
    if line.units_per_day == 1 and line.dose_stated is False:
        return t["dose_assumed"]
    return t["dose"][line.units_per_day]


def medicine_lines(n: int, line: Line, t: dict) -> tuple[list[str], float]:
    v = line.verdict
    if line.brand is None:
        return [f"{n}. {line.display_name}", "   " + t["unknown"]], 0.0
    b, unit = line.brand, t["unit"][line.brand.product.form]
    kind = " ".join(x for x in (t["release"][b.product.release], t["form"][b.product.form]) if x)
    out = [f"{n}. {b.name} — {composition_text(b)} ({kind})"]
    label = t["paid"] if line.price_source == "paid" else t["market"]
    paid, saved = f"{line.paid_per_unit:.2f}", 0.0
    if v.status == MATCH:
        g = v.generic
        out += ["   " + t["match"].format(name=g.name, code=g.drug_code),
                "   " + t["prices"].format(label=label, paid=paid, generic=f"{g.price_per_unit:.2f}", unit=unit),
                "   " + t["saving"].format(dose=dose_phrase(line, t), saving=f"{v.savings['monthly_saving']:.2f}",
                                           percent=f"{v.savings['percent']:g}")]
        saved = v.savings["monthly_saving"]
    elif v.status == GENERIC_NOT_CHEAPER:
        out.append("   " + t["not_cheaper"].format(name=v.generic.name, generic=f"{v.generic.price_per_unit:.2f}",
                                                    paid=paid, unit=unit))
    else:
        out.append("   " + t["no_match"])
    if v.overcharged and line.price_source == "paid":
        out += ["   " + t["overcharge"].format(max=f"{v.max_legal_per_unit:.2f}", paid=paid, unit=unit),
                "   " + t["complaint"]]
    return out, saved


def answer_in(lines: list[Line], lang: str = "hi") -> str:
    t = STRINGS.get(lang, HI)
    out, total = [t["title"]], 0.0
    for n, line in enumerate(lines, 1):
        more, saved = medicine_lines(n, line, t)
        out += more
        total += saved
    if total > 0:
        out.append(t["total"].format(month=f"{total:.2f}", year=f"{total * 12:.2f}"))
    out.append(t["safety"])
    return "\n".join(out)
