extends RefCounted
# Starter menu/tutorial translations. Untranslated game and server text remains English.
const LOCALES = ["en","ne","hi","es","zh","ar"]
const LANGUAGES = ["English","नेपाली","हिन्दी","Español","简体中文","العربية"]
# Columns: Nepali, Hindi, Spanish, Simplified Chinese, Arabic.
const TEXT = {
    "LANGUAGE": ["भाषा","भाषा","IDIOMA","语言","اللغة"],
    "THE BOARD IS YOURS": ["बोर्ड तपाईंको हो","बोर्ड आपका है","EL TABLERO ES TUYO","棋盘由你掌控","اللوحة لك"],
    "PLAY FREE — PRACTICE": ["निःशुल्क अभ्यास खेल्नुहोस्","मुफ़्त अभ्यास खेलें","JUGAR GRATIS — PRÁCTICA","免费练习","العب مجانًا — تدريب"],
    "SELECT GAME ROOM": ["खेल कोठा छान्नुहोस्","खेल कक्ष चुनें","ELEGIR SALA","选择游戏房间","اختر غرفة اللعب"],
    "PLAY & CONNECT": ["खेल्नुहोस् र जोडिनुहोस्","खेलें और जुड़ें","JUGAR Y CONECTAR","游戏与社交","اللعب والتواصل"],
    "ONLINE ACCOUNT & LOBBY": ["अनलाइन खाता र लबी","ऑनलाइन खाता और लॉबी","CUENTA Y SALA EN LÍNEA","在线账户与大厅","الحساب والردهة"],
    "MATCH SETUP — 2–8 PLAYERS": ["खेल सेटअप — २–८ खेलाडी","मैच सेटअप — २–८ खिलाड़ी","CONFIGURAR PARTIDA — 2–8","比赛设置 — 2–8 人","إعداد المباراة — ٢–٨ لاعبين"],
    "CHAT & CALL DEMO": ["च्याट र कल डेमो","चैट और कॉल डेमो","DEMO DE CHAT Y LLAMADAS","聊天与通话演示","عرض الدردشة والمكالمات"],
    "WALLET & REWARDS": ["वालेट र पुरस्कार","वॉलेट और पुरस्कार","MONEDERO Y PREMIOS","钱包与奖励","المحفظة والمكافآت"],
    "DAILY REWARD  +500": ["दैनिक पुरस्कार +५००","दैनिक पुरस्कार +५००","RECOMPENSA DIARIA +500","每日奖励 +500","مكافأة يومية +٥٠٠"],
    "COIN STORE": ["सिक्का पसल","सिक्का स्टोर","TIENDA DE MONEDAS","金币商店","متجر العملات"],
    "TRANSACTION HISTORY": ["लेनदेन इतिहास","लेनदेन इतिहास","HISTORIAL DE TRANSACCIONES","交易记录","سجل المعاملات"],
    "YOUR GAME": ["तपाईंको खेल","आपका खेल","TU JUEGO","你的游戏","لعبتك"],
    "MATCH HISTORY": ["खेल इतिहास","मैच इतिहास","HISTORIAL DE PARTIDAS","比赛记录","سجل المباريات"],
    "PLAYERS & SETTINGS": ["खेलाडी र सेटिङहरू","खिलाड़ी और सेटिंग्स","JUGADORES Y AJUSTES","玩家与设置","اللاعبون والإعدادات"],
    "HOW TO PLAY": ["कसरी खेल्ने","कैसे खेलें","CÓMO JUGAR","玩法介绍","طريقة اللعب"],
    "BACK": ["फर्कनुहोस्","वापस","VOLVER","返回","رجوع"],
    "CANCEL": ["रद्द गर्नुहोस्","रद्द करें","CANCELAR","取消","إلغاء"],
    "SAVE SETTINGS": ["सेटिङहरू बचत गर्नुहोस्","सेटिंग्स सहेजें","GUARDAR AJUSTES","保存设置","حفظ الإعدادات"],
    "Player 1 name": ["खेलाडी १ को नाम","खिलाड़ी १ का नाम","Nombre del jugador 1","玩家 1 姓名","اسم اللاعب ١"],
    "Player 2 name": ["खेलाडी २ को नाम","खिलाड़ी २ का नाम","Nombre del jugador 2","玩家 2 姓名","اسم اللاعب ٢"],
    "Sound effects": ["ध्वनि प्रभाव","ध्वनि प्रभाव","Efectos de sonido","音效","المؤثرات الصوتية"],
    "Free board themes": ["निःशुल्क बोर्ड शैलीहरू","मुफ़्त बोर्ड थीम","Estilos gratuitos","免费棋盘主题","سمات اللوحة المجانية"],
    "SHOOT": ["हान्नुहोस्","शॉट","TIRAR","击球","اضرب"],
    "READY / SHOW CARDS": ["तयार / कार्ड देखाउनुहोस्","तैयार / पत्ते दिखाएँ","LISTO / VER CARTAS","准备 / 查看牌","جاهز / إظهار البطاقات"],
    "NEW GAME": ["नयाँ खेल","नया खेल","NUEVA","新游戏","جديد"],
    "PAUSE": ["रोक्नुहोस्","रोकें","PAUSA","暂停","إيقاف"],
    "RESUME": ["जारी","जारी रखें","SEGUIR","继续","متابعة"],
    "HOME": ["गृह","होम","INICIO","主页","الرئيسية"],
    "CHAT": ["च्याट","चैट","CHAT","聊天","دردشة"],
    "POS: %d%%": ["स्थान: %d%%","स्थान: %d%%","POS: %d%%","位置: %d%%","الموضع: %d%%"],
    "ANGLE: %d°": ["कोण: %d°","कोण: %d°","ÁNG.: %d°","角度: %d°","الزاوية: %d°"],
    "POWER: %d%%": ["बल: %d%%","बल: %d%%","POT.: %d%%","力度: %d%%","القوة: %d%%"],
    "Skill, strategy and cards • %d players • %d bots": ["सीप, रणनीति र कार्ड • %d खेलाडी • %d बट","कौशल, रणनीति और पत्ते • %d खिलाड़ी • %d बॉट","Habilidad, estrategia y cartas • %d jugadores • %d bots","技巧、策略与扑克牌 • %d 玩家 • %d 电脑","مهارة واستراتيجية وبطاقات • %d لاعبين • %d آليين"],
    "COIN WALLET  •  %d": ["सिक्का वालेट • %d","सिक्का वॉलेट • %d","MONEDERO • %d","金币钱包 • %d","محفظة العملات • %d"],
    "Local demo • no real payments or cash value": ["स्थानीय डेमो • वास्तविक भुक्तानी वा नगद मूल्य छैन","स्थानीय डेमो • वास्तविक भुगतान या नकद मूल्य नहीं","Demo local • sin pagos ni valor en efectivo","本地演示 • 无真实支付或现金价值","عرض محلي • لا مدفوعات حقيقية أو قيمة نقدية"],
    "Wallet unavailable": ["वालेट उपलब्ध छैन","वॉलेट उपलब्ध नहीं","Monedero no disponible","钱包不可用","المحفظة غير متاحة"],
    "Practice and rooms use virtual coins only.": ["अभ्यास र कोठामा भर्चुअल सिक्का मात्र प्रयोग हुन्छन्।","अभ्यास और कक्षों में केवल आभासी सिक्के हैं।","La práctica y las salas solo usan monedas virtuales.","练习与房间仅使用虚拟金币。","التدريب والغرف تستخدم عملات افتراضية فقط."],
    "1. Deal cards": ["१. कार्ड बाँड्नुहोस्","१. पत्ते बाँटें","1. Repartir cartas","1. 发牌","١. توزيع البطاقات"],
    "2. Aim and shoot": ["२. निशाना लगाएर हान्नुहोस्","२. निशाना लगाकर शॉट लें","2. Apuntar y tirar","2. 瞄准与击球","٢. التصويب والضرب"],
    "3. Match ranks": ["३. दर्जा मिलाउनुहोस्","३. अंक मिलाएँ","3. Emparejar valores","3. 匹配点数","٣. مطابقة الرتب"],
    "4. Fouls and winning": ["४. फाउल र जित","४. फ़ाउल और जीत","4. Faltas y victoria","4. 犯规与获胜","٤. المخالفات والفوز"],
    "For 2–7 players, deal seven cards each. Eight players receive five each.": ["२–७ खेलाडीलाई सात कार्ड; आठ खेलाडीलाई पाँच कार्ड।","२–७ खिलाड़ियों को सात पत्ते; आठ खिलाड़ियों को पाँच पत्ते।","De 2 a 7 jugadores reciben siete cartas; ocho reciben cinco.","2–7 人每人七张牌；8 人每人五张牌。","لكل لاعب سبع بطاقات عند ٢–٧ لاعبين، وخمس عند ثمانية."],
    "Move the striker along the baseline. Adjust angle and power, then shoot.": ["स्ट्राइकरलाई आधार रेखामा सार्नुहोस्। कोण र बल मिलाएर हान्नुहोस्।","स्ट्राइकर को आधार रेखा पर खिसकाएँ। कोण व बल चुनकर शॉट लें।","Mueve el percutor por la línea base. Ajusta el ángulo y la potencia y tira.","沿底线移动击球子，调整角度和力度后击球。","حرّك الضارب على خط البداية، واضبط الزاوية والقوة ثم اضرب."],
    "Coins 1–13 match A–K; coin 19 matches Q. Pocketing a rank removes every matching card from all hands.": ["सिक्का १–१३ ले A–K र १९ ले Q जनाउँछ। मिल्ने सिक्का परेपछि सबै हातबाट त्यो दर्जाका सबै कार्ड हट्छन्।","सिक्के १–१३ A–K से और १९ Q से मिलते हैं। सिक्का डालने पर सभी हाथों के समान अंक वाले पत्ते हटते हैं।","Las monedas 1–13 corresponden a A–K; la 19 a Q. Al embolsar una, se retiran todas las cartas de ese valor.","1–13 号棋子对应 A–K，19 号对应 Q。入袋后移除所有玩家手中该点数的牌。","العملات ١–١٣ تقابل A–K، و١٩ تقابل Q. إدخال عملة يزيل كل البطاقات المطابقة من جميع الأيدي."],
    "Neutral coins 14–18 and a pocketed striker cause a penalty card when available. The first empty hand wins; if several hands empty together, the shooter wins (provisional rule).": ["तटस्थ सिक्का १४–१८ वा स्ट्राइकर पकेट भए उपलब्ध हुँदा जरिवाना कार्ड थपिन्छ। पहिलो खाली हात जित्छ; धेरै हात एकैचोटि खाली भए हान्ने खेलाडी जित्छ (अस्थायी नियम)।","तटस्थ सिक्के १४–१८ या स्ट्राइकर पॉकेट होने पर उपलब्ध दंड पत्ता मिलता है। पहला खाली हाथ जीतता है; एक साथ कई खाली हों तो शूटर जीतता है (अस्थायी नियम)।","Las monedas 14–18 y embolsar el percutor conllevan una carta de penalización si hay disponible. Gana la primera mano vacía; si varias se vacían juntas, gana quien tira (regla provisional).","14–18 号中立棋子或击球子入袋时，若有牌则增加惩罚牌。最先清空手牌者获胜；若同时清空，则击球者获胜（暂定规则）。","العملات المحايدة ١٤–١٨ أو إدخال الضارب تضيف بطاقة جزاء إن توفرت. يفوز أول لاعب تفرغ يده، وعند التعادل يفوز الضارب (قاعدة مؤقتة)."]
}
static var installed: bool = false
static func apply(locale: String) -> void:
    if not installed:
        for i in range(1,LOCALES.size()):
            var translation = Translation.new()
            translation.locale = LOCALES[i]
            for key in TEXT:
                translation.add_message(key,TEXT[key][i-1])
            TranslationServer.add_translation(translation)
        installed = true
    TranslationServer.set_locale(locale if locale in LOCALES else "en")
