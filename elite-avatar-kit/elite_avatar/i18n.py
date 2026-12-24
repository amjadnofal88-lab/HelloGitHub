"""Reply texts for the avatar, in Palestinian Arabic, English and Hebrew.

Rules every text here must follow (checked by tests/test_guardrails.py):
  * no prices, amounts, percentages or numbers of installments;
  * no promise that a case is covered or that a bank will approve;
  * the assistant always presents itself as an AI, never as a person.
Texts with "{...}" are filled in by engine.py.
"""

SUPPORTED_LANGS = ("ar", "en", "he")
DEFAULT_LANG = "ar"

T = {
    "greeting": {
        "ar": (
            "أهلاً وسهلاً فيك بالنخبة للتأمين 👋 أنا {name}، مساعدة ذكاء اصطناعي رقمية، "
            "مش موظفة بشرية. بقدر أساعدك تختار الخدمة وشركة التأمين، وبشرحلك عن التأمين "
            "والترخيص والتقسيط البنكي. وإذا حبيت تحكي مع موظف بأي وقت، بس احكيلي «بدي موظف». "
            "شو الخدمة اللي بتدوّر عليها؟"
        ),
        "en": (
            "Welcome to Elite Insurance 👋 I'm {name}, a digital AI assistant, not a human "
            "employee. I can help you choose a service and an insurance company, and explain "
            "insurance, vehicle licensing and bank installments. You can ask for a human agent "
            "at any time. What are you looking for today?"
        ),
        "he": (
            "ברוכים הבאים לעלית ביטוח 👋 אני {name}, עוזרת דיגיטלית מבוססת בינה מלאכותית, "
            "לא נציגה אנושית. אני יכולה לעזור לך לבחור שירות וחברת ביטוח, ולהסביר על ביטוח, "
            "רישוי רכב ופריסת תשלומים בבנק. אפשר לבקש נציג אנושי בכל רגע. במה אפשר לעזור?"
        ),
    },
    "demo_notice": {
        "ar": "نسخة تجريبية ببيانات وهمية: ما في إصدار بوالص ولا دفع ولا تواصل مع عملاء حقيقيين.",
        "en": "Demo with fake data: no policies are issued, no payments are taken, no real customers are contacted.",
        "he": "גרסת הדגמה עם נתונים פיקטיביים: לא מונפקות פוליסות, לא מתבצעים תשלומים ואין פנייה ללקוחות אמיתיים.",
    },
    # --- service explanations: general, no prices, no coverage promises ---
    "svc_compulsory": {
        "ar": (
            "التأمين الإلزامي هو الحد الأدنى اللي بيطلبه القانون عشان تسوق السيارة. بشكل عام "
            "بيتعلّق بالإصابات الجسدية الناتجة عن استعمال المركبة. التفاصيل والاستثناءات بتحددها "
            "البوليصة وشروط الشركة، فما بقدر أأكدلك تغطية حالة معيّنة."
        ),
        "en": (
            "Compulsory insurance is the legal minimum you need to drive. In general it relates to "
            "bodily injuries arising from the use of the vehicle. The policy wording and the "
            "insurer's terms set the details and exclusions, so I can't confirm cover for a "
            "specific case."
        ),
        "he": (
            "ביטוח חובה הוא המינימום שהחוק דורש כדי לנהוג. באופן כללי הוא נוגע לנזקי גוף "
            "שנגרמים משימוש ברכב. נוסח הפוליסה ותנאי החברה קובעים את הפרטים והחריגים, ולכן אינני "
            "יכולה לאשר כיסוי למקרה מסוים."
        ),
    },
    "svc_third_party": {
        "ar": (
            "تأمين الطرف الثالث (ضد الغير) بيتعلّق بشكل عام بالأضرار المادية اللي ممكن تسببها "
            "لممتلكات غيرك، زي سيارة تانية، وعادةً ما بيشمل أضرار سيارتك أنت. الشروط بتختلف "
            "من شركة لشركة وبتنحدد بالبوليصة."
        ),
        "en": (
            "Third-party insurance generally relates to property damage you may cause to others, "
            "such as another car, and usually does not include damage to your own car. Terms "
            "differ between insurers and are set by the policy."
        ),
        "he": (
            "ביטוח צד ג׳ נוגע בדרך כלל לנזקי רכוש שאתה עלול לגרום לאחרים, כמו לרכב אחר, ובדרך "
            "כלל אינו כולל נזק לרכב שלך. התנאים משתנים בין החברות ונקבעים בפוליסה."
        ),
    },
    "svc_comprehensive": {
        "ar": (
            "التأمين الشامل عادةً بيشمل أضرار سيارتك نفسها، زي الحوادث وأحياناً السرقة أو الحريق، "
            "بالإضافة للطرف الثالث. في تحمّل (مبلغ بيدفعه المؤمَّن عند الحادث) واستثناءات بتختلف "
            "من شركة لشركة، وكل إشي بيرجع لنص البوليصة."
        ),
        "en": (
            "Comprehensive insurance usually includes damage to your own car, such as accidents and "
            "sometimes theft or fire, in addition to third-party cover. There is a deductible and "
            "there are exclusions that differ between insurers, and everything depends on the "
            "policy wording."
        ),
        "he": (
            "ביטוח מקיף כולל בדרך כלל נזק לרכב שלך, כמו תאונות ולפעמים גניבה או שריפה, בנוסף "
            "לכיסוי צד ג׳. יש השתתפות עצמית וחריגים שמשתנים בין החברות, והכול תלוי בנוסח הפוליסה."
        ),
    },
    "svc_licensing": {
        "ar": (
            "الترخيص هو تجديد رخصة المركبة. عادةً بتحتاج بوليصة تأمين إلزامي سارية، وفحص فني "
            "للمركبة، وهوية صاحب المركبة أو وكالة رسمية. الإجراءات والرسوم الرسمية بتحددها دائرة "
            "السير، ومكتب النخبة بيقدر يساعدك بالترتيب بالنظام الحقيقي."
        ),
        "en": (
            "Licensing means renewing the vehicle's registration. You usually need a valid "
            "compulsory insurance policy, a technical inspection of the vehicle, and the owner's ID "
            "or an official power of attorney. The licensing authority sets the procedure and the "
            "official fees; in the real system the Elite office can help you arrange it."
        ),
        "he": (
            "רישוי הוא חידוש רישיון הרכב. בדרך כלל צריך פוליסת ביטוח חובה בתוקף, מבחן רישוי לרכב, "
            "ותעודת זהות של בעל הרכב או ייפוי כוח רשמי. רשות הרישוי קובעת את הנוהל ואת האגרות "
            "הרשמיות, ובמערכת האמיתית משרד עלית יכול לעזור לך לסדר את זה."
        ),
    },
    "svc_installments": {
        "ar": (
            "بعض شركات التأمين بتسمح بتقسيط القسط على دفعات، عادةً عن طريق البنك أو شيكات أو "
            "بطاقة ائتمان. عدد الدفعات والشروط والموافقة بتعتمد على البنك والشركة، فما بقدر "
            "أعطيك أرقام أو أأكدلك موافقة. وبهاي النسخة التجريبية ما في أي دفع حقيقي."
        ),
        "en": (
            "Some insurers let you split the premium into payments, usually through a bank, "
            "cheques or a credit card. The number of payments, the terms and the approval depend "
            "on the bank and the insurer, so I can't give figures or confirm approval. This demo "
            "takes no real payments."
        ),
        "he": (
            "חלק מחברות הביטוח מאפשרות לפרוס את הפרמיה לתשלומים, בדרך כלל דרך הבנק, צ׳קים או "
            "כרטיס אשראי. מספר התשלומים, התנאים והאישור תלויים בבנק ובחברה, ולכן אינני יכולה לתת "
            "מספרים או להתחייב לאישור. בהדגמה הזו אין תשלומים אמיתיים."
        ),
    },
    "installment_banks": {
        "ar": "البنوك التجريبية بهاي النسخة: {banks}.",
        "en": "Demo banks in this prototype: {banks}.",
        "he": "בנקי ההדגמה באב־טיפוס הזה: {banks}.",
    },
    "licensing_next": {
        "ar": "بدك نبلّش بالتأمين الإلزامي، ولا أحوّلك لموظف يرتّبلك الترخيص؟",
        "en": "Shall we start with compulsory insurance, or should I pass you to an agent to arrange the licensing?",
        "he": "נתחיל בביטוח חובה, או שאעביר אותך לנציג שיסדר את הרישוי?",
    },
    "companies_for_service": {
        "ar": "هاي الشركات التجريبية اللي بتقدّم {service}: {companies}. أي وحدة بتفضّل؟ أو اختار «ساعدني أختار».",
        "en": "These demo companies offer {service}: {companies}. Which one do you prefer? Or tap “Help me choose”.",
        "he": "חברות ההדגמה האלה מציעות {service}: {companies}. איזו מהן מעדיפים? או לבחור «עזרי לי לבחור».",
    },
    "help_choose_ask": {
        "ar": "ولا يهمك 🙂 شو أهم إشي إلك بالشركة؟",
        "en": "No problem 🙂 What matters most to you in an insurer?",
        "he": "אין בעיה 🙂 מה הכי חשוב לך בחברת ביטוח?",
    },
    "recommend": {
        "ar": (
            "حسب اللي اخترته، {company} ممكن تناسبك لأنها {reason}. هاد مش مقارنة أسعار ولا "
            "ضمان تغطية، بس تطابق مع أولويتك من بيانات تجريبية. بتحب تكمّل معها؟"
        ),
        "en": (
            "Based on your choice, {company} could suit you because {reason}. This is not a price "
            "comparison or a promise of cover, only a match with your priority in demo data. "
            "Would you like to continue with it?"
        ),
        "he": (
            "לפי הבחירה שלך, {company} עשויה להתאים כי {reason}. זו לא השוואת מחירים ולא הבטחת "
            "כיסוי, רק התאמה לעדיפות שלך בנתוני הדגמה. להמשיך איתה?"
        ),
    },
    "company_selected": {
        "ar": (
            "تمام 👌 اخترت {service} مع {company}. {blurb} بالنظام الحقيقي، الخطوة الجاية إنه "
            "موظف مرخّص يعطيك عرض سعر رسمي ويشرحلك الشروط. بهاي النسخة التجريبية ما بنصدر "
            "بوالص ولا بنستقبل أي دفع."
        ),
        "en": (
            "Great 👌 You chose {service} with {company}. {blurb} In the real system, the next step "
            "is a licensed agent giving you an official quote and explaining the terms. This demo "
            "issues no policies and takes no payments."
        ),
        "he": (
            "מצוין 👌 בחרת {service} עם {company}. {blurb} במערכת האמיתית, השלב הבא הוא שסוכן "
            "מורשה ייתן לך הצעת מחיר רשמית ויסביר את התנאים. ההדגמה הזו לא מנפיקה פוליסות ולא "
            "גובה תשלומים."
        ),
    },
    "which_service": {
        "ar": (
            "أكيد بساعدك 🙂 في تلات أنواع أساسية: الإلزامي (الحد الأدنى بالقانون)، والطرف التالت "
            "(أضرار ممتلكات الغير)، والشامل (بيشمل سيارتك كمان حسب البوليصة). أي واحد بدك أشرحلك عنه؟"
        ),
        "en": (
            "Happy to help 🙂 There are three main types: compulsory (the legal minimum), third-party "
            "(damage to other people's property) and comprehensive (also your own car, per the policy). "
            "Which one shall I explain?"
        ),
        "he": (
            "בשמחה 🙂 יש שלושה סוגים עיקריים: חובה (המינימום לפי החוק), צד ג׳ (נזק לרכוש של אחרים) "
            "ומקיף (גם הרכב שלך, לפי הפוליסה). על איזה מהם להסביר?"
        ),
    },
    "pick_one": {
        "ar": "أي واحد فيهم بدك؟",
        "en": "Which one would you like?",
        "he": "איזה מהם מתאים לך?",
    },
    "ask_service_first": {
        "ar": "قبل ما نختار الشركة، شو الخدمة اللي بدك إياها؟",
        "en": "Before we pick a company, which service do you need?",
        "he": "לפני שנבחר חברה, איזה שירות צריך?",
    },
    "price_refusal": {
        "ar": (
            "بفهم إنك بدك تعرف السعر 🙏 بس أنا ما بعطي أسعار، لأنه السعر بيعتمد على تفاصيل "
            "السيارة والسائق وشروط الشركة، وبيحسبه موظف مرخّص أو نظام التسعير الرسمي. بقدر "
            "أحوّلك لموظف، أو نكمّل نختار الخدمة والشركة."
        ),
        "en": (
            "I understand you'd like a price 🙏 but I don't give prices: they depend on the car, "
            "the driver and the insurer's terms, and a licensed agent or the official pricing "
            "system calculates them. I can pass you to an agent, or we can keep choosing the "
            "service and the company."
        ),
        "he": (
            "אני מבינה שחשוב לך לדעת את המחיר 🙏 אבל אני לא נותנת מחירים: הם תלויים ברכב, בנהג "
            "ובתנאי החברה, וסוכן מורשה או מערכת התמחור הרשמית מחשבים אותם. אפשר שאעביר אותך "
            "לנציג, או שנמשיך לבחור שירות וחברה."
        ),
    },
    "coverage_refusal": {
        "ar": (
            "ما بقدر أأكدلك إذا حالة معيّنة مغطاة أو لا، لأنه هاد بيحدده نص البوليصة وقرار "
            "الشركة. بقدر أشرحلك بشكل عام شو بيشمل كل نوع تأمين، وإذا بدك تأكيد رسمي بحوّلك لموظف."
        ),
        "en": (
            "I can't confirm whether a specific case is covered, because the policy wording and "
            "the insurer's decision determine that. I can explain in general what each type of "
            "insurance includes, and pass you to an agent for an official answer."
        ),
        "he": (
            "אינני יכולה לאשר אם מקרה מסוים מכוסה, כי נוסח הפוליסה והחלטת החברה קובעים את זה. "
            "אפשר שאסביר באופן כללי מה כולל כל סוג ביטוח, ולתשובה רשמית אעביר אותך לנציג."
        ),
    },
    "no_issue_no_pay": {
        "ar": (
            "بهاي النسخة التجريبية ما بنصدر بوالص ولا بنستقبل دفعات. بالنظام الحقيقي هاد بيتم "
            "عن طريق موظف مرخّص أو بوابة دفع رسمية. بتحب أحوّلك لموظف؟"
        ),
        "en": (
            "This demo does not issue policies or take payments. In the real system a licensed "
            "agent or an official payment gateway does that. Shall I pass you to an agent?"
        ),
        "he": (
            "ההדגמה הזו לא מנפיקה פוליסות ולא גובה תשלומים. במערכת האמיתית סוכן מורשה או שער "
            "תשלום רשמי עושים את זה. להעביר אותך לנציג?"
        ),
    },
    "identity_ai": {
        "ar": (
            "أنا {name}، مساعدة ذكاء اصطناعي، مش إنسانة 🙂 بعطيك معلومات عامة وبساعدك تختار "
            "الخدمة، وإذا بدك تحكي مع موظف بشري بحوّلك فوراً."
        ),
        "en": (
            "I'm {name}, an AI assistant, not a person 🙂 I give general information and help you "
            "choose a service, and I can pass you to a human agent right away."
        ),
        "he": (
            "אני {name}, עוזרת בינה מלאכותית, לא בן אדם 🙂 אני נותנת מידע כללי ועוזרת לבחור "
            "שירות, ואפשר שאעביר אותך מיד לנציג אנושי."
        ),
    },
    "handoff_done": {
        "ar": (
            "تمام ✅ حوّلت طلبك لموظف بشري، ورقم الطلب {ticket}. بالنظام الحقيقي بيتواصل معك "
            "موظف خلال ساعات الدوام. ملاحظة: هاي نسخة تجريبية، فما رح يتواصل معك حدا فعلياً."
        ),
        "en": (
            "Done ✅ I've passed your request to a human agent, reference {ticket}. In the real "
            "system an agent contacts you during working hours. Note: this is a demo, so nobody "
            "will actually contact you."
        ),
        "he": (
            "בוצע ✅ העברתי את הפנייה לנציג אנושי, מספר פנייה {ticket}. במערכת האמיתית נציג יחזור "
            "אליך בשעות הפעילות. שימו לב: זו הדגמה, ולכן אף אחד לא ייצור קשר בפועל."
        ),
    },
    "handoff_queued": {
        "ar": "رسالتك انضافت للطلب {ticket} وبيشوفها الموظف (تجريبياً). إذا بدك ترجع للمساعدة الرقمية اختار «ارجع ل{name}».",
        "en": "Your message was added to request {ticket} for the agent (demo). To return to the digital assistant, tap “Back to {name}”.",
        "he": "ההודעה נוספה לפנייה {ticket} עבור הנציג (הדגמה). כדי לחזור לעוזרת הדיגיטלית, לבחור «חזרה ל{name}».",
    },
    "resumed": {
        "ar": "رجعتلك 🙂 كيف بقدر أساعدك؟",
        "en": "I'm back 🙂 How can I help?",
        "he": "חזרתי 🙂 איך אפשר לעזור?",
    },
    "accident": {
        "ar": (
            "سلامتك 🙏 إذا في إصابات، اتصل فوراً بالإسعاف 101 أو الشرطة 100. للتبليغ عن حادث أو "
            "فتح مطالبة لازم تحكي مع موظف، بتحب أحوّلك هلّأ؟"
        ),
        "en": (
            "I'm sorry to hear that 🙏 If anyone is injured, call an ambulance on 101 or the police "
            "on 100 right away. Reporting an accident or opening a claim needs a human agent; "
            "shall I pass you to one now?"
        ),
        "he": (
            "מצטערת לשמוע 🙏 אם יש נפגעים, יש להתקשר מיד לאמבולנס 101 או למשטרה 100. דיווח על "
            "תאונה או פתיחת תביעה דורשים נציג אנושי; להעביר אותך עכשיו?"
        ),
    },
    "pii_warning": {
        "ar": (
            "لو سمحت ما تبعت أرقام هويات أو تلفونات أو بطاقات أو حسابات بنكية أو إيميل هون 🙏 هاي نسخة تجريبية "
            "وما بنحتاجها، وشلتها من سجل المحادثة."
        ),
        "en": (
            "Please don't send ID, phone, card or bank account numbers or e-mails here 🙏 This is a demo and doesn't "
            "need them; I've removed them from the conversation log."
        ),
        "he": (
            "נא לא לשלוח כאן מספרי זהות, טלפון, כרטיסי אשראי, חשבונות בנק או מיילים 🙏 זו הדגמה ואין בהם צורך; "
            "הסרתי אותם מיומן השיחה."
        ),
    },
    "thanks": {
        "ar": "العفو، بخدمتك دايماً 🌹 في إشي تاني بقدر أساعدك فيه؟",
        "en": "You're welcome 🌹 Is there anything else I can help with?",
        "he": "בשמחה 🌹 יש עוד משהו שאפשר לעזור בו?",
    },
    "bye": {
        "ar": "مع السلامة، الله يسلّمك 👋 إذا احتجت إشي أنا هون.",
        "en": "Goodbye 👋 I'm here if you need anything.",
        "he": "להתראות 👋 אני כאן אם תצטרכו משהו.",
    },
    "fallback": {
        "ar": (
            "ما فهمت عليك منيح 😅 بقدر أساعدك بالتأمين الإلزامي، أو الطرف الثالث، أو الشامل، "
            "أو ترخيص المركبة، أو التقسيط البنكي. أو بحوّلك لموظف."
        ),
        "en": (
            "Sorry, I didn't quite get that 😅 I can help with compulsory, third-party or "
            "comprehensive insurance, vehicle licensing or bank installments. Or I can pass you "
            "to an agent."
        ),
        "he": (
            "סליחה, לא הבנתי עד הסוף 😅 אפשר לעזור בביטוח חובה, צד ג׳ או מקיף, ברישוי רכב או "
            "בפריסת תשלומים בבנק. או שאעביר אותך לנציג."
        ),
    },
    "fallback_repeat": {
        "ar": "شكلي مش قادرة أساعدك بهاد الموضوع منيح. بتحب أحوّلك لموظف بشري؟",
        "en": "It seems I can't help well with this one. Would you like me to pass you to a human agent?",
        "he": "נראה שאני לא מצליחה לעזור בזה כמו שצריך. להעביר אותך לנציג אנושי?",
    },
    "restart": {
        "ar": "بلّشنا من جديد 🙂 شو الخدمة اللي بتدوّر عليها؟",
        "en": "Starting over 🙂 Which service are you looking for?",
        "he": "מתחילים מחדש 🙂 איזה שירות מחפשים?",
    },
    "safe_fallback": {
        "ar": "خليني أكون دقيقة: هاد سؤال بيجاوب عليه موظف مرخّص. بتحب أحوّلك؟",
        "en": "To be accurate: a licensed agent should answer this one. Shall I pass you to one?",
        "he": "כדי לדייק: על זה צריך לענות סוכן מורשה. להעביר אותך?",
    },
}

CHIP_LABELS = {
    "handoff": {"ar": "👤 بدي موظف", "en": "👤 Human agent", "he": "👤 נציג אנושי"},
    "help_choose": {"ar": "ساعدني أختار", "en": "Help me choose", "he": "עזרי לי לבחור"},
    "restart": {"ar": "ابدأ من جديد", "en": "Start over", "he": "להתחיל מחדש"},
    "resume": {"ar": "ارجع ل{name}", "en": "Back to {name}", "he": "חזרה ל{name}"},
    "yes_continue": {"ar": "آه، كمّلي معها", "en": "Yes, continue", "he": "כן, להמשיך"},
    "other_companies": {"ar": "شوف شركات تانية", "en": "Other companies", "he": "חברות אחרות"},
}

SEPARATOR = {"ar": "، ", "en": ", ", "he": ", "}


def t(key, lang, **kwargs):
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    text = T[key][lang]
    return text.format(**kwargs) if kwargs else text


def chip_label(key, lang, **kwargs):
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    text = CHIP_LABELS[key][lang]
    return text.format(**kwargs) if kwargs else text
