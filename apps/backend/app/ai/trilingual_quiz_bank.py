from __future__ import annotations

import random

from app.models.student import PreferredLanguage

# Format per subject: list of (question, [optA, optB, optC, optD], correct_idx, explanation)

ROMAN_URDU_MCQ_BANK: dict[str, list[tuple[str, list[str], int, str]]] = {
    "physics": [
        ("Electric Potential Difference (Voltage) ka SI unit kya hai?", ["Ampere", "Volt", "Ohm", "Watt"], 1, "Electric potential difference (voltage) ko Volt (V) mein naapa jata hai."),
        ("Ohm's Law ke mutabiq conductor mein behne wala current kis ke directly proportional hota hai?", ["Resistance", "Potential difference (Voltage)", "Lambai (Length)", "Mass"], 1, "Ohm's Law kehta hai V = IR; constant temperature par current voltage ke directly proportional hota hai."),
        ("Aik vibration mukammal karne ke liye jo waqt darkar hota hai usay kya kehte hain?", ["Frequency", "Amplitude", "Time Period", "Wavelength"], 2, "Aik mukammal vibration ka waqt Time Period (T) kehlata hai, jiska unit second hai."),
        ("In mein se kaunsi wave chalne ke liye material medium ki zaroorat rakhti hai?", ["Light wave", "Radio wave", "Sound wave (Awaaz)", "X-ray"], 2, "Sound wave aik mechanical wave hai jise safar karne ke liye solid, liquid ya gas medium chahiye."),
        ("Frequency ka SI unit kya hai?", ["Meter", "Second", "Hertz (Hz)", "Newton"], 2, "Frequency ka SI unit Hertz (Hz) hai jo aik second mein vibrations ki tadaad batata hai."),
        ("Vacuum mein roshni (light) ki raftar taqreeban kitni hoti hai?", ["3 × 10⁶ m/s", "3 × 10⁸ m/s", "3 × 10⁴ m/s", "1.5 × 10⁸ m/s"], 1, "Vacuum mein light aur electromagnetic waves ki speed 3 × 10⁸ m/s hoti hai."),
        ("Qareeb-nazri (Myopia / Short-sightedness) theek karne ke liye kaunsa lens istemal hota hai?", ["Convex lens", "Concave lens", "Plane mirror", "Prism"], 1, "Concave (diverging) lens roshni ki shuaon ko phaila kar image ko retina par focus karta hai."),
        ("Kaunsa logic gate sirf us waqt HIGH (1) output deta hai jab SAARE inputs HIGH (1) hon?", ["OR gate", "NOT gate", "AND gate", "NOR gate"], 2, "AND gate tabhi 1 output deta hai jab dono ya saare inputs 1 hon."),
    ],
    "chemistry": [
        ("25°C par khalis (pure) neutral pani ki pH value kitni hoti hai?", ["0", "5", "7", "14"], 2, "Khalis pani neutral hota hai is liye iski pH value 7 hoti hai."),
        ("Jab acid kisi carbonate ke saath react karta hai to kaunsi gas banti hai?", ["Oxygen", "Hydrogen", "Carbon dioxide (CO₂)", "Nitrogen"], 2, "Acid aur metal carbonate ke reaction se salt, pani aur CO₂ gas paida hoti hai."),
        ("Alkanes ka general formula kya hai?", ["CₙH₂ₙ", "CₙH₂ₙ₊₂", "CₙH₂ₙ₋₂", "CₙHₙ"], 1, "Alkanes saturated hydrocarbons hain jinka general formula CₙH₂ₙ₊₂ hota hai."),
        ("Sirka (Vinegar) mein kaunsa acid maujood hota hai?", ["Hydrochloric acid", "Acetic acid", "Sulfuric acid", "Nitric acid"], 1, "Sirka darasal Acetic acid (CH₃COOH) ka dilute solution hota hai."),
        ("Acidic solution mein blue litmus paper dalne par uska rang kya ho jata hai?", ["Red (Surkh)", "Green (Sabz)", "Blue hi rehta hai", "Yellow (Peela)"], 0, "Acids blue litmus paper ko red (surkh) kar dete hain."),
        ("Dynamic equilibrium par reversible reaction mein kya hota hai?", ["Forward reaction ruk jata hai", "Reverse reaction ruk jata hai", "Forward aur reverse reaction ki speed barabar hoti hai", "Concentration zero ho jati hai"], 2, "Dynamic equilibrium par forward aur reverse dono reactions barabar raftar se chalte rehte hain."),
        ("In mein se kaunsa vitamin pani mein hal-pazeer (water-soluble) hai?", ["Vitamin A", "Vitamin D", "Vitamin C", "Vitamin K"], 2, "Vitamin B-complex aur Vitamin C pani mein hal-pazeer (water-soluble) hote hain."),
    ],
    "biology": [
        ("Insano mein gason ke tabadlay (gaseous exchange) ki bunyadi jagah kaunsi hai?", ["Dil (Heart)", "Phephron ke Alveoli", "Maida (Stomach)", "Gurda (Kidney)"], 1, "Phephron mein maujood alveoli bareek theliyan hain jahan oxygen aur CO₂ ka tabadla hota hai."),
        ("Insani gurday (kidney) ki bunyadi functional unit kya kehlati hai?", ["Neuron", "Nephron", "Alveolus", "Villus"], 1, "Har gurday mein lakhon nephrons hote hain jo khoon ko filter kar ke urine banate hain."),
        ("Dimagh (Brain) ka kaunsa hissa jism ka tawazun (balance) control karta hai?", ["Cerebrum", "Cerebellum", "Medulla", "Hypothalamus"], 1, "Cerebellum jism ke muscles, harkat aur balance ko control karta hai."),
        ("Wirasat (Genetics) ka baani (Father of Genetics) kise kaha jata hai?", ["Charles Darwin", "Gregor Mendel", "Louis Pasteur", "Robert Hooke"], 1, "Gregor Mendel ne matar ke paudon par tajurbaat kar ke wirasat ke qawaneen daryaft kiye."),
        ("DNA mein Adenine (A) hamesha kis ke saath pair banata hai?", ["Cytosine (C)", "Guanine (G)", "Thymine (T)", "Uracil (U)"], 2, "DNA mein A hamesha T ke saath aur C hamesha G ke saath jorta hai."),
        ("Khoon mein glucose (sugar) ki miqdar ko kaunsa hormone control karta hai?", ["Adrenaline", "Insulin", "Thyroxine", "Testosterone"], 1, "Pancreas se kharij hone wala Insulin hormone khoon mein sugar ko normal rakhta hai."),
        ("Jism ke andaruni mahol ko mutawazin rakhne ke amal ko kya kehte hain?", ["Metabolism", "Homeostasis", "Osmosis", "Respiration"], 1, "Homeostasis se murad bahar ki tabdeeli ke bawajood andaruni mahol ko barqarar rakhna hai."),
    ],
    "mathematics": [
        ("Quadratic equation ki standard shakal (form) kaunsi hai?", ["ax + b = 0", "ax² + bx + c = 0 (a ≠ 0)", "ax³ + bx = 0", "a/x + b = 0"], 1, "Quadratic equation ki degree 2 hoti hai aur standard form ax² + bx + c = 0 (a ≠ 0) hai."),
        ("Agar discriminant b² - 4ac = 0 ho to quadratic equation ke roots kaise honge?", ["Imaginary", "Real aur mukhtalif", "Real aur barabar (Equal)", "Undefined"], 2, "Jab b² - 4ac = 0 ho to dono roots barabar aur real (-b/2a) hote hain."),
        ("sin²θ + cos²θ ki qeemat (value) kya hoti hai?", ["0", "1", "2", "tan θ"], 1, "Trigonometry ki bunyadi identity ke mutabiq sin²θ + cos²θ = 1 hota hai."),
        ("Equation ax² + bx + c = 0 ke roots ka majmua (Sum of roots α + β) kis ke barabar hai?", ["c/a", "-b/a", "b/a", "-c/a"], 1, "Roots ka sum α + β = -b/a aur product αβ = c/a hota hai."),
        ("Aisi line jo circle ko sirf aik point par touch kare usay kya kehte hain?", ["Chord", "Secant", "Tangent", "Diameter"], 2, "Tangent woh line hai jo circle ko sirf aik nuqtay par choo kar guzarti hai."),
        ("Agar A = {1, 2, 3} aur B = {2, 3, 4} hon, to A ∩ B (Intersection) kya hoga?", ["{1, 4}", "{2, 3}", "{1, 2, 3, 4}", "{}"], 1, "Intersection (∩) mein sirf dono sets ke mushtarik (common) elements aate hain: {2, 3}."),
        ("4, 8, 12, aur 16 ka Arithmetic Mean (ausat) kya hai?", ["8", "10", "12", "14"], 1, "Mean = (4 + 8 + 12 + 16) / 4 = 40 / 4 = 10."),
    ],
    "computer": [
        ("C language mein screen par formatted output dikhane ke liye kaunsa function use hota hai?", ["scanf()", "printf()", "input()", "getch()"], 1, "printf() function C language mein screen par text aur variables print karne ke liye use hota hai."),
        ("C mein kaunsa loop kam az kam aik baar zaroor chalta hai chahe condition false ho?", ["for loop", "while loop", "do-while loop", "nested loop"], 2, "do-while loop pehle body chalata hai aur baad mein condition check karta hai."),
        ("C language mein array ke pehle element ka index kya hota hai?", ["1", "0", "-1", "2"], 1, "C mein array indexing 0 se shuru hoti hai."),
        ("C language mein logical AND operator ka symbol kya hai?", ["&", "&&", "||", "!"], 1, "&& logical AND operator hai jabke || logical OR hai."),
        ("printf() aur scanf() use karne ke liye kaunsi header file include karna zaroori hai?", ["math.h", "string.h", "stdio.h", "stdlib.h"], 2, "stdio.h (Standard Input Output) header file mein printf aur scanf define hote hain."),
        ("Kisi maslay ko hal karne ke tarteeb-war steps ko kya kehte hain?", ["Compiler", "Algorithm", "Identifier", "Operand"], 1, "Algorithm kisi problem ko solve karne ke step-by-step tareeqay ko kehte hain."),
    ],
    "english": [
        ("'She writes a letter.' ka sahi Passive Voice chunein:", ["A letter was written by her.", "A letter is written by her.", "A letter is being written by her.", "A letter has written by her."], 1, "Present Indefinite active ('writes') passive mein 'is + 3rd form (written)' ban jata hai."),
        ("'The wind whispered through the trees.' mein kaunsi Figure of Speech hai?", ["Simile", "Metaphor", "Personification", "Hyperbole"], 2, "Be-jaan cheez (wind) ko insani sifat (whispered) dena Personification kehlata hai."),
        ("Lafz 'Perseverance' ka sahi hum-maani (Synonym) kya hai?", ["Laziness", "Persistence", "Fear", "Anger"], 1, "Perseverance ka matlab mustaqil-mizaji ya Persistence hai."),
        ("In mein se kaunsa jumla Present Perfect Tense ka sahi istemal hai?", ["He have finished his homework.", "He has finished his homework.", "He finishing his homework.", "He had finish his homework."], 1, "Singular subject 'He' ke saath 'has + 3rd form (finished)' lagta hai."),
        ("'She ran quickly' mein lafz 'quickly' kaunsa part of speech hai?", ["Adjective", "Noun", "Adverb", "Preposition"], 2, "'Quickly' verb 'ran' ki wazahat kar raha hai, is liye yeh Adverb hai."),
    ],
    "pakistan": [
        ("Pakistan ka 1973 ka Aaeen (Constitution) kab nafiz hua?", ["23 March 1973", "14 August 1973", "11 September 1973", "25 December 1973"], 1, "1973 ka Aaeen 14 August 1973 ko nafiz kiya gaya."),
        ("1973 ke Aaeen ke mutabiq Pakistan ki Parliament kin do aiwanon par mushtamil hai?", ["National Assembly aur Provincial Assemblies", "Senate aur National Assembly", "Senate aur Supreme Court", "Cabinet aur Senate"], 1, "Majlis-e-Shoora (Parliament) Upper House (Senate) aur Lower House (National Assembly) par mushtamil hai."),
        ("Mangla Dam kis darya (river) par tameer kiya gaya hai?", ["Darya-e-Sindh", "Darya-e-Jhelum", "Darya-e-Chenab", "Darya-e-Ravi"], 1, "Mangla Dam Azad Kashmir mein Darya-e-Jhelum par banaya gaya hai."),
        ("In mein se kaunsa mulk SAARC ka buniyaadi rukan (member) hai?", ["Pakistan", "Kazakhstan", "Turkey", "Iran"], 0, "Pakistan SAARC (South Asian Association for Regional Cooperation) ka bunyadi member hai."),
        ("Pakistan ka pehla dry port 1973 mein kis shehar mein qaim hua?", ["Karachi", "Lahore", "Multan", "Peshawar"], 1, "Lahore Dry Port (Mughalpura) 1973 mein qaim hone wala Pakistan ka pehla dry port tha."),
    ],
    "islamiat": [
        ("Quran Majeed mein kul kitni Suratein hain?", ["110", "114", "120", "99"], 1, "Quran Majeed mein kul 114 Suratein aur 30 Paray hain."),
        ("Kis Surah ko 'Quran ka Dil' (Heart of the Quran) kaha jata hai?", ["Surah Al-Fatiha", "Surah Al-Baqarah", "Surah Yaseen", "Surah Al-Ikhlas"], 2, "Hadith mein Surah Yaseen ko Quran Majeed ka dil qarar diya gaya hai."),
        ("Ghazwa-e-Badr kis Hijri saal mein pesh aya?", ["1 Hijri", "2 Hijri", "3 Hijri", "5 Hijri"], 1, "Ghazwa-e-Badr 17 Ramazan 2 Hijri ko lara gaya."),
        ("Lafz 'Zakat' ke lughwi maani kya hain?", ["Namaz", "Paak karna aur barhna", "Roza", "Hijrat"], 1, "Zakat ke maani maal ko paak karna aur us mein barkat/barhotri hona hai."),
        ("Sulh-e-Hudaibiyah kis Hijri saal mein hui?", ["4 Hijri", "6 Hijri", "8 Hijri", "10 Hijri"], 1, "Sulh-e-Hudaibiyah 6 Hijri mein Musalmano aur Quraish-e-Makkah ke darmiyan hui."),
    ],
    "urdu": [
        ("Shairi mein kisi mashhoor tareekhi waqiye ki taraf ishara karna kya kehlata hai?", ["Tashbeeh", "Talmeeh", "Isteara", "Qafiya"], 1, "Talmeeh se murad kisi tareekhi, mazhabi ya adabi waqiye ki taraf ishara karna hai."),
        ("Ghazal ke pehle sher ko kya kehte hain jiske dono misray hum-qafiya hon?", ["Maqta", "Matla", "Radeef", "Bait"], 1, "Ghazal ka pehla sher jiske dono misray hum-qafiya hon, Matla kehlata hai."),
        ("Shair ka woh mukhtasar naam jo woh apni shairi mein istemal karta hai kya kehlata hai?", ["Khitab", "Laqab", "Takhallus", "Kuniyat"], 2, "Shair ke qalmi ya shairi naam ko Takhallus kehte hain (jaise Iqbal ya Ghalib)."),
        ("Lafz 'Urdu' kis zaban ka lafz hai jiske maani lashkar hain?", ["Arabi", "Farsi", "Turki (Turkish)", "Sanskrit"], 2, "Urdu Turki zaban ka lafz hai jiske maani lashkar ya fauj ke hain."),
        ("Allama Iqbal ko kis khitab se yaad kiya jata hai?", ["Shair-e-Mashriq", "Baba-e-Urdu", "Shehenshah-e-Ghazal", "Musawwir-e-Gham"], 0, "Allama Muhammad Iqbal ko Shair-e-Mashriq aur Mufakkir-e-Pakistan kaha jata hai."),
    ],
}

URDU_MCQ_BANK: dict[str, list[tuple[str, list[str], int, str]]] = {
    "physics": [
        ("الیکٹرک پوٹینشل ڈفرنس (وولٹیج) کا SI یونٹ کیا ہے؟", ["ایمپیئر", "وولٹ", "اوہم", "واٹ"], 1, "الیکٹرک پوٹینشل ڈفرنس کو وولٹ (V) میں ناپا جاتا ہے۔"),
        ("اوہم کے قانون (Ohm's Law) کے مطابق کنڈکٹر میں بہنے والا کرنٹ کس کے راست متناسب ہوتا ہے؟", ["ریزسٹنس", "پوٹینشل ڈفرنس (وولٹیج)", "لمبائی", "ماس"], 1, "اوہم کے قانون (V = IR) کے مطابق مستقل درجہ حرارت پر کرنٹ وولٹیج کے راست متناسب ہوتا ہے۔"),
        ("ایک مکمل ارتعاش (Vibration) کے لیے درکار وقت کو کیا کہتے ہیں؟", ["فریکوئنسی", "ایمپلی ٹیوڈ", "ٹائم پیریڈ", "ویو لینتھ"], 2, "ایک مکمل چکر یا ارتعاش کے وقت کو ٹائم پیریڈ (T) کہتے ہیں۔"),
        ("ان میں سے کون سی موج (Wave) کو آگے بڑھنے کے لیے مادی واسطے (Medium) کی ضرورت ہوتی ہے؟", ["روشنی کی موج", "ریڈیو ویو", "آواز کی موج (Sound Wave)", "ایکس رے"], 2, "آواز کی موج ایک مکینیکل ویو ہے جسے گزرنے کے لیے ٹھوس، مائع یا گیس کی ضرورت ہوتی ہے۔"),
        ("فریکوئنسی (Frequency) کا SI یونٹ کیا ہے؟", ["میٹر", "سیکنڈ", "ہرٹز (Hz)", "نیوٹن"], 2, "فریکوئنسی کو ہرٹز (Hz) میں ناپا جاتا ہے۔"),
        ("خلا (Vacuum) میں روشنی کی رفتار تقریباً کتنی ہوتی ہے؟", ["3 × 10⁶ m/s", "3 × 10⁸ m/s", "3 × 10⁴ m/s", "1.5 × 10⁸ m/s"], 1, "خلا میں روشنی کی رفتار 3 × 10⁸ میٹر فی سیکنڈ ہوتی ہے۔"),
        ("قریب نظری (Myopia) کے نقص کو دور کرنے کے لیے کون سا لینز استعمال ہوتا ہے؟", ["محدب لینز (Convex)", "مقعر لینز (Concave)", "سادہ آئینہ", "پرزم"], 1, "مقعر (Concave) لینز روشنی کی شعاعوں کو پھیلا کر ریٹینا پر واضح عکس بناتا ہے۔"),
    ],
    "chemistry": [
        ("25°C پر خالص نیوٹرل پانی کی pH ویلیو کتنی ہوتی ہے؟", ["0", "5", "7", "14"], 2, "خالص پانی نیوٹرل ہوتا ہے اس لیے اس کی pH ویلیو 7 ہوتی ہے۔"),
        ("جب تیزاب (Acid) کسی کاربونیٹ کے ساتھ عمل کرتا ہے تو کون سی گیس خارج ہوتی ہے؟", ["آکسیجن", "ہائیڈروجن", "کاربن ڈائی آکسائیڈ (CO₂)", "نائٹروجن"], 2, "تیزاب اور کاربونیٹ کے تعامل سے نمک، پانی اور کاربن ڈائی آکسائیڈ گیس بنتی ہے۔"),
        ("الکینز (Alkanes) کا عمومی فارمولا کیا ہے؟", ["CₙH₂ₙ", "CₙH₂ₙ₊₂", "CₙH₂ₙ₋₂", "CₙHₙ"], 1, "الکینز سیر شدہ ہائیڈروکاربن ہیں جن کا عمومی فارمولا CₙH₂ₙ₊₂ ہے۔"),
        ("سرکہ (Vinegar) میں کون سا تیزاب پایا جاتا ہے؟", ["ہائیڈروکلورک ایسڈ", "ایسیٹک ایسڈ", "سلفیورک ایسڈ", "نائٹرک ایسڈ"], 1, "سرکہ دراصل ایسیٹک ایسڈ (CH₃COOH) کا ہلکا محلول ہے۔"),
        ("تیزابی محلول میں نیلا لٹمس پیپر ڈبونے پر اس کا رنگ کیسا ہو جاتا ہے؟", ["سرخ (Red)", "سبز (Green)", "نیلا ہی رہتا ہے", "پیلا (Yellow)"], 0, "تیزاب نیلے لٹمس پیپر کو سرخ کر دیتے ہیں۔"),
        ("ان میں سے کون سا وٹامن پانی میں حل پذیر (Water-Soluble) ہے؟", ["وٹامن A", "وٹامن D", "وٹامن C", "وٹامن K"], 2, "وٹامن B کمپلیکس اور وٹامن C پانی میں حل پذیر ہوتے ہیں۔"),
    ],
    "biology": [
        ("انسانوں میں گیسوں کے تبادلے کی بنیادی جگہ کون سی ہے؟", ["دل", "پھیپھڑوں کے ایلویولائی (Alveoli)", "معدہ", "گردہ"], 1, "پھیپھڑوں میں موجود ایلویولائی میں آکسیجن اور کاربن ڈائی آکسائیڈ کا تبادلہ ہوتا ہے۔"),
        ("انسانی گردے (Kidney) کی بنیادی فعلی اکائی کیا کہلاتی ہے؟", ["نیوران", "نیفرون (Nephron)", "ایلویولس", "ولس"], 1, "ہر گردے میں لاکھوں نیفرونز ہوتے ہیں جو خون صاف کر کے پیشاب بناتے ہیں۔"),
        ("دماغ کا کون سا حصہ جسم کا توازن (Balance) برقرار رکھتا ہے؟", ["سیریبرم", "سیری بیلم (Cerebellum)", "میڈولا", "ہائپوتھیلمس"], 1, "سیری بیلم جسم کے عضلات، حرکت اور توازن کو کنٹرول کرتا ہے۔"),
        ("علمِ وراثت (Genetics) کا بانی کسے کہا جاتا ہے؟", ["چارلس ڈارون", "گریگر مینڈل", "لوئیس پاسچر", "رابرٹ ہک"], 1, "گریگر مینڈل نے مٹر کے پودوں پر تجربات سے وراثت کے قوانین دریافت کیے۔"),
        ("خون میں گلوکوز (شوگر) کی مقدار کو کون سا ہارمون کنٹرول کرتا ہے؟", ["ایڈرینالین", "انسولین (Insulin)", "تھائراکسن", "ٹیسٹوسٹیرون"], 1, "لبلبے سے خارج ہونے والا انسولین ہارمون خون میں شوگر کی سطح کو متوازن رکھتا ہے۔"),
        ("جسم کے اندرونی ماحول کو متوازن رکھنے کا عمل کیا کہلاتا ہے؟", ["میٹابولزم", "ہومیوسٹیسس (Homeostasis)", "آسموسس", "ریسپائریشن"], 1, "ہومیوسٹیسس بیرونی تبدیلیوں کے باوجود جسم کے اندرونی ماحول کو مستحکم رکھتا ہے۔"),
    ],
    "mathematics": [
        ("دو درجی مساوات (Quadratic Equation) کی معیاری شکل کون سی ہے؟", ["ax + b = 0", "ax² + bx + c = 0 (a ≠ 0)", "ax³ + bx = 0", "a/x + b = 0"], 1, "دو درجی مساوات کی معیاری شکل ax² + bx + c = 0 ہوتی ہے جہاں a ≠ 0 ہو۔"),
        ("اگر فرق کنندہ (Discriminant) b² - 4ac = 0 ہو تو مساوات کے روٹس کیسے ہوں گے؟", ["غیر حقیقی", "حقیقی اور مختلف", "حقیقی اور برابر", "غیر معین"], 2, "جب b² - 4ac = 0 ہو تو دونوں روٹس حقیقی اور برابر ہوتے ہیں۔"),
        ("sin²θ + cos²θ کی قیمت کیا ہوتی ہے؟", ["0", "1", "2", "tan θ"], 1, "تکونیات کے بنیادی کلیے کے مطابق sin²θ + cos²θ = 1 ہوتا ہے۔"),
        ("ایسا خط جو دائرے کو صرف ایک نقطے پر چھوئے، کیا کہلاتا ہے؟", ["وتر (Chord)", "قاطع (Secant)", "مماس (Tangent)", "قطر (Diameter)"], 2, "مماس (Tangent) دائرے کو صرف ایک نقطے پر چھوتا ہے۔"),
        ("4، 8، 12 اور 16 کا حسابی اوسط (Arithmetic Mean) کیا ہے؟", ["8", "10", "12", "14"], 1, "اوسط = (4 + 8 + 12 + 16) / 4 = 40 / 4 = 10۔"),
    ],
    "computer": [
        ("C لینگویج میں سکرین پر آؤٹ پٹ دکھانے کے لیے کون سا فنکشن استعمال ہوتا ہے؟", ["scanf()", "printf()", "input()", "getch()"], 1, "C لینگویج میں سکرین پر پرنٹ کرنے کے لیے printf() استعمال ہوتا ہے۔"),
        ("C میں کون سا لوپ کم از کم ایک بار ضرور چلتا ہے چاہے شرط غلط ہو؟", ["for loop", "while loop", "do-while loop", "nested loop"], 2, "do-while لوپ پہلے کوڈ چلاتا ہے اور آخر میں شرط چیک کرتا ہے۔"),
        ("C لینگویج میں ارے (Array) کے پہلے عنصر کا انڈیکس کیا ہوتا ہے؟", ["1", "0", "-1", "2"], 1, "C لینگویج میں ارے کا انڈیکس 0 سے شروع ہوتا ہے۔"),
        ("printf() اور scanf() کے لیے کون سی ہیڈر فائل شامل کرنا ضروری ہے؟", ["math.h", "string.h", "stdio.h", "stdlib.h"], 2, "stdio.h ہیڈر فائل میں ان پٹ اور آؤٹ پٹ فنکشنز موجود ہوتے ہیں۔"),
        ("کسی مسئلے کو حل کرنے کے مرحلہ وار طریقہ کار کو کیا کہتے ہیں؟", ["کمپائلر", "الگورتھم (Algorithm)", "ویری ایبل", "آپریٹر"], 1, "الگورتھم کسی مسئلے کو حل کرنے کے ترتیب وار مراحل کا مجموعہ ہے۔"),
    ],
    "english": [
        ("جملہ 'She writes a letter.' کا درست Passive Voice منتخب کریں:", ["A letter was written by her.", "A letter is written by her.", "A letter is being written by her.", "A letter has written by her."], 1, "Present Indefinite کا Passive Voice 'is/am/are + 3rd form' سے بنتا ہے۔"),
        ("لفظ 'Perseverance' کا درست مترادف (Synonym) کیا ہے؟", ["Laziness", "Persistence (استقامت)", "Fear", "Anger"], 1, "Perseverance کا مطلب مستقل مزاجی اور استقامت (Persistence) ہے۔"),
        ("'She ran quickly' میں لفظ 'quickly' کون سا Part of Speech ہے؟", ["Adjective", "Noun", "Adverb (متعلق فعل)", "Preposition"], 2, "'Quickly' فعل 'ran' کی کیفیت بیان کر رہا ہے، اس لیے یہ Adverb ہے۔"),
        ("لفظ 'Generous' (سخی) کا متضاد (Antonym) کیا ہے؟", ["Kind", "Stingy (کنجوس)", "Helpful", "Brave"], 1, "Generous کا متضاد Stingy یعنی کنجوس ہے۔"),
    ],
    "pakistan": [
        ("پاکستان کا 1973 کا آئین کب نافذ ہوا؟", ["23 مارچ 1973", "14 اگست 1973", "11 ستمبر 1973", "25 دسمبر 1973"], 1, "1973 کا آئین 14 اگست 1973 کو نافذ کیا گیا۔"),
        ("1973 کے آئین کے مطابق پاکستان کی پارلیمنٹ کن دو ایوانوں پر مشتمل ہے؟", ["قومی اور صوبائی اسمبلیاں", "سینٹ اور قومی اسمبلی", "سینٹ اور سپریم کورٹ", "کابینہ اور سینٹ"], 1, "مجلسِ شوریٰ (پارلیمنٹ) ایوانِ بالا (سینٹ) اور ایوانِ زیریں (قومی اسمبلی) پر مشتمل ہے۔"),
        ("منگلا ڈیم کس دریا پر تعمیر کیا گیا ہے؟", ["دریائے سندھ", "دریائے جہلم", "دریائے چناب", "دریائے راوی"], 1, "منگلا ڈیم آزاد کشمیر میں دریائے جہلم پر بنایا گیا ہے۔"),
        ("پاکستان کا پہلا ڈرائی پورٹ 1973 میں کس شہر میں قائم کیا گیا؟", ["کراچی", "لاہور", "ملتان", "پشاور"], 1, "لاہور ڈرائی پورٹ (مغلپورہ) 1973 میں قائم ہونے والا پاکستان کا پہلا ڈرائی پورٹ تھا۔"),
        ("پاکستان اور افغانستان کو کون سا پہاڑی سلسلہ جدا کرتا ہے؟", ["قراقرم", "ہمالیہ", "ہندوکش", "کوہستانِ نمک"], 2, "سلسلہ کوہ ہندوکش پاکستان کے شمال مغرب میں افغانستان کی سرحد کے ساتھ واقع ہے۔"),
    ],
    "islamiat": [
        ("قرآن مجید میں کل کتنی سورتیں ہیں؟", ["110", "114", "120", "99"], 1, "قرآن مجید میں کل 114 سورتیں اور 30 پارے ہیں۔"),
        ("کس سورۃ کو 'قرآن کا دل' کہا جاتا ہے؟", ["سورۃ الفاتحہ", "سورۃ البقرہ", "سورۃ یٰسین", "سورۃ الاخلاص"], 2, "حدیث مبارکہ میں سورۃ یٰسین کو قرآن مجید کا دل قرار دیا گیا ہے۔"),
        ("غزوہ بدر کس ہجری سال میں پیش آیا؟", ["1 ہجری", "2 ہجری", "3 ہجری", "5 ہجری"], 1, "غزوہ بدر 17 رمضان المبارک 2 ہجری کو پیش آیا۔"),
        ("لفظ 'زکوٰۃ' کے لغوی معنی کیا ہیں؟", ["نماز", "پاک کرنا اور بڑھنا", "روزہ", "ہجرت"], 1, "زکوٰۃ کے لغوی معنی پاکیزگی اور نشوونما کے ہیں۔"),
        ("صلح حدیبیہ کس ہجری سال میں ہوئی؟", ["4 ہجری", "6 ہجری", "8 ہجری", "10 ہجری"], 1, "صلح حدیبیہ 6 ہجری میں مسلمانوں اور قریشِ مکہ کے درمیان ہوئی۔"),
    ],
    "urdu": [
        ("شاعری میں کسی مشہور تاریخی واقعے یا قصے کی طرف اشارہ کرنا کیا کہلاتا ہے؟", ["تشبیہ", "تلمیح", "استعارہ", "قافیہ"], 1, "تلمیح سے مراد کسی مشہور تاریخی، مذہبی یا ادبی واقعے کی طرف اشارہ کرنا ہے۔"),
        ("غزل کے پہلے شعر کو کیا کہتے ہیں جس کے دونوں مصرعے ہم قافیہ ہوں؟", ["مقطع", "مطلع", "ردیف", "بیت"], 1, "غزل یا قصیدے کا پہلا شعر جس کے دونوں مصرعے ہم قافیہ ہوں، مطلع کہلاتا ہے۔"),
        ("شاعر کا وہ مختصر نام جو وہ اپنی شاعری میں استعمال کرتا ہے، کیا کہلاتا ہے؟", ["خطاب", "لقب", "تخلص", "کنیت"], 2, "شاعر کے قلمی یا شعری نام کو تخلص کہتے ہیں، جیسے غالب یا اقبال۔"),
        ("لفظ 'اردو' کس زبان کا لفظ ہے جس کے معنی لشکر ہیں؟", ["عربی", "فارسی", "ترکی", "سنسکرت"], 2, "اردو ترکی زبان کا لفظ ہے جس کے معنی لشکر یا فوج کے ہیں۔"),
        ("علامہ اقبال کو کس خطاب سے یاد کیا جاتا ہے؟", ["شاعرِ مشرق", "بابائے اردو", "شہنشاہِ غزل", "مصورِ غم"], 0, "علامہ محمد اقبال کو شاعرِ مشرق اور مفکرِ پاکستان کہا جاتا ہے۔"),
    ],
}


def generate_dynamic_trilingual_mcqs(
    count: int, language: PreferredLanguage
) -> list[tuple[str, list[str], int, str]]:
    """Generates fresh randomized Math/Physics MCQs natively in English, Roman Urdu, or Urdu."""
    generated: list[tuple[str, list[str], int, str]] = []
    for _ in range(count):
        kind = random.choice(["linear", "discriminant", "ohm"])
        if kind == "linear":
            a = random.randint(2, 7)
            x = random.randint(2, 9)
            b = random.randint(1, 12)
            c = a * x + b
            distractors = list({x + 1, max(1, x - 1), x + 2, x + 3} - {x})[:3]
            opts = [str(x)] + [str(d) for d in distractors]
            random.shuffle(opts)
            correct_idx = opts.index(str(x))
            if language == PreferredLanguage.URDU:
                q_text = f"مساوات حل کریں اور x کی قیمت معلوم کریں: {a}x + {b} = {c}"
                expl = f"دونوں طرف سے {b} تفریق کریں: {a}x = {c - b}، پھر {a} پر تقسیم کریں تو x = {x}۔"
            elif language == PreferredLanguage.ROMAN_URDU:
                q_text = f"Equation hal karein aur x ki qeemat maloom karein: {a}x + {b} = {c}"
                expl = f"Dono taraf se {b} minus karein: {a}x = {c - b}. Phir {a} par divide karein: x = {x}."
            else:
                q_text = f"Solve for x: {a}x + {b} = {c}"
                expl = f"Subtract {b} from both sides: {a}x = {c - b}. Divide by {a}: x = {x}."
            generated.append((q_text, opts, correct_idx, expl))
        elif kind == "discriminant":
            a = random.randint(1, 3)
            b = random.randint(4, 9)
            c = random.randint(1, 5)
            disc = b * b - 4 * a * c
            distractors = list({disc + 4, disc - 4, b * b + 4 * a * c, disc + 2} - {disc})[:3]
            opts = [str(disc)] + [str(d) for d in distractors]
            random.shuffle(opts)
            correct_idx = opts.index(str(disc))
            if language == PreferredLanguage.URDU:
                q_text = f"مساوات {a}x² + {b}x + {c} = 0 کا فرق کنندہ (b² - 4ac) معلوم کریں:"
                expl = f"فارمولے کے مطابق Δ = ({b})² - 4({a})({c}) = {b*b} - {4*a*c} = {disc}۔"
            elif language == PreferredLanguage.ROMAN_URDU:
                q_text = f"Equation {a}x² + {b}x + {c} = 0 ka discriminant (b² - 4ac) maloom karein:"
                expl = f"Formula: Δ = b² - 4ac = ({b})² - 4({a})({c}) = {b*b} - {4*a*c} = {disc}."
            else:
                q_text = f"Find the discriminant (b² - 4ac) of {a}x² + {b}x + {c} = 0:"
                expl = f"Using Δ = b² - 4ac = ({b})² - 4({a})({c}) = {b*b} - {4*a*c} = {disc}."
            generated.append((q_text, opts, correct_idx, expl))
        else:
            r = random.randint(2, 10)
            v_i = random.randint(2, 6)
            v = v_i * r
            distractors = list({v + r, max(1, v - r), v + 2, v * 2} - {v})[:3]
            opts = [f"{v} V"] + [f"{d} V" for d in distractors]
            random.shuffle(opts)
            correct_idx = opts.index(f"{v} V")
            if language == PreferredLanguage.URDU:
                q_text = f"اگر {r} Ω ریزسٹر میں سے {v_i} A کرنٹ گزر رہا ہو تو وولٹیج (V = IR) کتنا ہوگا؟"
                expl = f"اوہم کے قانون کے مطابق V = I × R = {v_i} × {r} = {v} V۔"
            elif language == PreferredLanguage.ROMAN_URDU:
                q_text = f"Agar {r} Ω resistor mein se {v_i} A current guzar raha ho to voltage (V = IR) kitna hoga?"
                expl = f"Ohm's Law ke mutabiq V = I × R = {v_i} A × {r} Ω = {v} V."
            else:
                q_text = f"If a current of {v_i} A flows through a {r} Ω resistor, what is the voltage (V = IR)?"
                expl = f"By Ohm's Law, V = I × R = {v_i} A × {r} Ω = {v} V."
            generated.append((q_text, opts, correct_idx, expl))
    return generated
