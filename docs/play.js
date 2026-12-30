/* Keyboard Master TR — Desktop-Parity Web Application (All 8 Screens) */
(function () {
  "use strict";

  const STORAGE_KEY = "kmtr_desktop_web_v2";
  const KB_ROWS = [
    ["q", "w", "e", "r", "t", "y", "u", "ı", "o", "p", "ğ", "ü"],
    ["a", "s", "d", "f", "g", "h", "j", "k", "l", "ş", "i"],
    ["z", "x", "c", "v", "b", "n", "m", "ö", "ç", "."],
  ];
  const LEFT_KEYS = new Set(["q","w","e","r","t","a","s","d","f","g","z","x","c","v","b"]);
  const RIGHT_KEYS = new Set(["y","u","ı","o","p","ğ","ü","h","j","k","l","ş","i","n","m","ö","ç","."]);
  const ALL_29 = new Set("abcçdefgğhıijklmnoöprsştuüvyz".split(""));

  const TR_Q_MAP = {
    KeyQ:["q","Q"], KeyW:["w","W"], KeyE:["e","E"], KeyR:["r","R"], KeyT:["t","T"],
    KeyY:["y","Y"], KeyU:["u","U"], KeyI:["ı","I"], KeyO:["o","O"], KeyP:["p","P"],
    BracketLeft:["ğ","Ğ"], BracketRight:["ü","Ü"],
    KeyA:["a","A"], KeyS:["s","S"], KeyD:["d","D"], KeyF:["f","F"], KeyG:["g","G"],
    KeyH:["h","H"], KeyJ:["j","J"], KeyK:["k","K"], KeyL:["l","L"],
    Semicolon:["ş","Ş"], Quote:["i","İ"],
    KeyZ:["z","Z"], KeyX:["x","X"], KeyC:["c","C"], KeyV:["v","V"], KeyB:["b","B"],
    KeyN:["n","N"], KeyM:["m","M"], Comma:["ö","Ö"], Period:["ç","Ç"], Slash:[".",":"],
    Backquote:['"',"é"], Digit1:["1","!"], Digit2:["2","'"], Digit3:["3","^"], Digit4:["4","+"],
    Digit5:["5","%"], Digit6:["6","&"], Digit7:["7","/"], Digit8:["8","("], Digit9:["9",")"],
    Digit0:["0","="], Minus:["*","?"], Equal:["-","_"], Backslash:[",",";"],
    IntlBackslash:["<",">"], Space:[" "," "],
  };

  const TIERS = {
    starter:      { icon:"🌱", tr:"Başlangıç", ko:"입문자", en:"Starter",      cpm:80,  acc:96.0, wk:94.0 },
    beginner:     { icon:"🍀", tr:"Temel",     ko:"초급자", en:"Beginner",     cpm:130, acc:97.0, wk:95.0 },
    intermediate: { icon:"🌿", tr:"Orta",      ko:"중급자", en:"Intermediate", cpm:220, acc:97.5, wk:96.0 },
    advanced:     { icon:"🔥", tr:"İleri",     ko:"상급자", en:"Advanced",     cpm:300, acc:98.0, wk:96.5 },
    master:       { icon:"👑", tr:"Usta %1",   ko:"마스터 1%", en:"Master 1%", cpm:400, acc:98.5, wk:97.0 },
  };

  const PROVERBS = [
    "damlaya damlaya göl olur.",
    "sakla samanı gelir zamanı.",
    "işleyen demir pas tutmaz.",
    "bir elin nesi var iki elin sesi var.",
    "sabır acıdır meyvesi tatlıdır.",
    "ağaç yaş iken eğilir.",
    "komşu komşunun külüne muhtaçtır.",
    "güneş girmeyen eve doktor girer.",
    "iyilik eden iyilik bulur.",
    "erken kalkan yol alır.",
  ];
  const DAILY_PHRASES = [
    "günaydın, bugün hava çok güzel görünüyor.",
    "merhaba, nasılsın? her şey yolunda mı?",
    "teşekkür ederim, gerçekten çok yardımcı oldun.",
    "bir bardak sıcak çay alabilir miyim lütfen?",
    "yarın sabah saat dokuzda istasyonda buluşalım.",
    "türkçe q klavye ile bakmadan hızlı yazabiliyorum.",
    "düzenli pratik yapmak doğruluğu ve hızı artırır.",
    "iyi akşamlar, kendine çok iyi bak görüşürüz.",
  ];
  const EXAM_PASSAGE =
    "türkiye cumhuriyeti sınırları içinde yaşayan her vatandaş günlük hayatında bilgisayar klavyesini etkin biçimde kullanmak ister. " +
    "on parmak yazım tekniği, ekrana bakarak ve parmakları temel sıradan ayırmadan düzenli ritimle yazmayı öğretir. " +
    "öncelikle doğruluk oranını yüksek tutmak gerekir çünkü hatasız yazma alışkanlığı zamanla doğal olarak hızı artırır. " +
    "özellikle türkçe karakterler olan ğ, ü, ş, i, ö ve ç tuşlarına doğru parmakla ulaşmak akıcılığı büyük ölçüde geliştirir. " +
    "her gün on beş dakika bilinçli pratik yapmak, birkaç hafta içinde kalıcı kas hafızası oluşturur ve zihinsel yorgunluğu azaltır.";

  const STAGES = [
    { id:"s01", n:1, tr:"1. Orta Sıra (Sol·Sağ·Karışık·İ)", ko:"1. 홈로우 (왼손·오른손·혼합·İ)", en:"1. Home Row (L·R·Mix·İ)",
      desc:{ tr:"A S D F ve J K L Ş temellerini sol/sağ ayrı pekiştirip İ harfini ekler.", ko:"왼손(ASDF)과 오른손(JKLŞ)을 각각 다진 뒤 혼합하고 İ를 추가합니다.", en:"Build left ASDF and right JKLŞ separately, combine, then add İ." },
      acts:[
        { id:"s01_l", kind:"drill", tr:"1-1. Sol El Orta (a s d f)", ko:"1-1. 왼손 홈로우 (a s d f)", en:"1-1. Left Home (a s d f)", keys:"asdf", newKeys:"asdf", count:36 },
        { id:"s01_r", kind:"drill", tr:"1-2. Sağ El Orta (j k l ş)", ko:"1-2. 오른손 홈로우 (j k l ş)", en:"1-2. Right Home (j k l ş)", keys:"jklş", newKeys:"jklş", count:36 },
        { id:"s01_m", kind:"drill", tr:"1-3. Orta 8 Tuş Karışık", ko:"1-3. 홈로우 8키 혼합", en:"1-3. Home 8 Keys Mix", keys:"asdfjklş", newKeys:"", count:44 },
        { id:"s01_i", kind:"drill", tr:"1-4. Orta Sıra + İ", ko:"1-4. 홈로우 + İ 확장", en:"1-4. Home Row + İ", keys:"asdfjklşi", newKeys:"i", count:44 },
      ]},
    { id:"s02", n:2, tr:"2. Orta Sıra Gerçek Kelimeler", ko:"2. 홈로우 실제 단어", en:"2. Home Row Words",
      desc:{ tr:"Sadece orta sıra harfleriyle gerçek Türkçe kelimeler.", ko:"홈로우 글자만으로 이루어진 실제 터키어 단어 연습.", en:"Real Turkish words using only home-row letters." },
      acts:[{ id:"s02_w", kind:"words", tr:"2-1. Orta Sıra Kelime Pratiği", ko:"2-1. 홈로우 단어 연습", en:"2-1. Home Row Words", keys:"asdfjklşi", newKeys:"", count:20 }]},
    { id:"s03", n:3, tr:"3. Merkez İşaret (T Y G H B N)", ko:"3. 중앙 검지 6키 (T Y G H B N)", en:"3. Center Index (T Y G H B N)",
      desc:{ tr:"Sol ve sağ işaret parmağıyla merkez 6 tuşu öğrenin.", ko:"양손 검지로 중앙 6개 키(T Y G H B N)를 익힙니다.", en:"Train both index fingers on center 6 keys." },
      acts:[
        { id:"s03_d", kind:"drill", tr:"3-1. Merkez 6 Tuş Pozisyon", ko:"3-1. 중앙 6키 자리 연습", en:"3-1. Center 6 Key Drill", keys:"asdfjklşityghbn", newKeys:"tyghbn", count:46 },
        { id:"s03_w", kind:"words", tr:"3-2. Orta + Merkez Kelimeler", ko:"3-2. 홈로우 + 중앙 단어", en:"3-2. Home + Center Words", keys:"asdfjklşityghbn", newKeys:"", count:22 },
      ]},
    { id:"s04", n:4, tr:"4. Orta + Üst Sıra (Sol·Sağ·ĞÜ)", ko:"4. 홈+윗줄 (왼·오·혼합·ĞÜ)", en:"4. Home + Top Row (L·R·ĞÜ)",
      desc:{ tr:"Sol el (QWER) → Sağ el (UIOP) → 16 tuş → +TYGHBN → +ĞÜ sırasıyla.", ko:"왼손(QWER)→오른손(UIOP)→혼합→+TYGHBN→+ĞÜ 순으로 확장합니다.", en:"Stepwise Left → Right → 16-key → +TYGHBN → +ĞÜ expansion." },
      acts:[
        { id:"s04_l", kind:"drill", tr:"4-1. Sol El Orta+Üst (asdfqwer)", ko:"4-1. 왼손 홈+윗줄 (asdfqwer)", en:"4-1. Left Home+Top", keys:"asdfqwer", newKeys:"qwer", count:40 },
        { id:"s04_r", kind:"drill", tr:"4-2. Sağ El Orta+Üst (jklşuıop)", ko:"4-2. 오른손 홈+윗줄 (jklşuıop)", en:"4-2. Right Home+Top", keys:"jklşuıop", newKeys:"uıop", count:40 },
        { id:"s04_m", kind:"drill", tr:"4-3. 16 Tuş Orta+Üst Karışık", ko:"4-3. 16키 홈+윗줄 혼합", en:"4-3. 16-Key Home+Top Mix", keys:"asdfjklşqweruıop", newKeys:"", count:46 },
        { id:"s04_c", kind:"drill", tr:"4-4. + Merkez (TYGHBN) Birleşik", ko:"4-4. + 중앙(TYGHBN) 결합", en:"4-4. + Center TYGHBN", keys:"asdfjklşiqweruıoptyghbn", newKeys:"", count:48 },
        { id:"s04_g", kind:"drill", tr:"4-5. + Ğ ve Ü Ekleme", ko:"4-5. + Ğ·Ü 추가 완성", en:"4-5. + Ğ and Ü", keys:"asdfjklşiqweruıopğütyghbn", newKeys:"ğü", count:48 },
      ]},
    { id:"s05", n:5, tr:"5. Orta + Üst Gerçek Kelimeler", ko:"5. 홈+윗줄 실제 단어", en:"5. Home + Top Words",
      desc:{ tr:"Orta ve üst sırayla oluşturulan zengin Türkçe kelimeler.", ko:"중간줄과 윗줄 글자로 이루어진 실제 터키어 단어.", en:"Rich Turkish words from home and top rows." },
      acts:[{ id:"s05_w", kind:"words", tr:"5-1. Orta+Üst Kelime Pratiği", ko:"5-1. 홈+윗줄 단어 연습", en:"5-1. Home+Top Words", keys:"asdfjklşiqweruıopğütyghbn", newKeys:"", count:24 }]},
    { id:"s06", n:6, tr:"6. Alt Sıra (Z X C V M Ö Ç .)", ko:"6. 아랫줄 (Z X C V M Ö Ç .)", en:"6. Bottom Row (Z X C V M Ö Ç .)",
      desc:{ tr:"Sol alt ve sağ alt sırayı ayrı çalışıp tüm harfleri birleştirin.", ko:"왼손·오른손 아랫줄을 나누어 익힌 뒤 전체 알파벳을 결합합니다.", en:"Master left & right bottom rows then unify all 29 letters." },
      acts:[
        { id:"s06_l", kind:"drill", tr:"6-1. Sol Alt (z x c v)", ko:"6-1. 왼손 아랫줄 (z x c v)", en:"6-1. Left Bottom", keys:"asdfzxcv", newKeys:"zxcv", count:40 },
        { id:"s06_r", kind:"drill", tr:"6-2. Sağ Alt (m ö ç .)", ko:"6-2. 오른손 아랫줄 (m ö ç .)", en:"6-2. Right Bottom", keys:"jklşimöç.", newKeys:"möç.", count:40 },
        { id:"s06_a", kind:"drill", tr:"6-3. Tüm Alt + Orta Birleşik", ko:"6-3. 전체 아랫줄+홈로우", en:"6-3. Full Bottom+Home", keys:"asdfjklşizxcvbnmöç.", newKeys:"", count:48 },
      ]},
    { id:"s07", n:7, tr:"7. Tüm Klavye Gerçek Kelimeler", ko:"7. 전체 키보드 실제 단어", en:"7. Full Keyboard Words",
      desc:{ tr:"29 Türkçe harfin tamamıyla yüksek frekanslı kelimeler.", ko:"터키어 29개 전체 알파벳 고빈도 실전 단어.", en:"High-frequency Turkish words using all 29 letters." },
      acts:[{ id:"s07_w", kind:"words", tr:"7-1. 29 Harf Kelime Pratiği", ko:"7-1. 29글자 전체 단어", en:"7-1. Full 29-Letter Words", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", count:26 }]},
    { id:"s08", n:8, tr:"8. Türkçe Çiftler & Sol/Sağ El", ko:"8. 터키어 쌍 & 왼손/오른손 강화", en:"8. TR Pairs & Hand Balance",
      desc:{ tr:"ı↔i, ğ↔ü, ö↔ç, ş↔s ayrımları ve sol/sağ el denge egzersizi.", ko:"헷갈리는 터키어 특수문자 쌍과 왼손·오른손 집중 강화.", en:"Disambiguate Turkish pairs and balance left/right hands." },
      acts:[
        { id:"s08_p", kind:"drill", tr:"8-1. Türkçe Özel Çiftler", ko:"8-1. 터키어 특수문자 쌍", en:"8-1. Turkish Special Pairs", keys:"ıiğüöçşs", newKeys:"ığıüöçş", count:46 },
        { id:"s08_l", kind:"drill", tr:"8-2. Sol El Güçlendirme", ko:"8-2. 왼손 집중 강화", en:"8-2. Left Hand Focus", keys:"qwertasdfgzxcvb", newKeys:"", count:44 },
        { id:"s08_r", kind:"drill", tr:"8-3. Sağ El Güçlendirme", ko:"8-3. 오른손 집중 강화", en:"8-3. Right Hand Focus", keys:"yuıopğühjklşinmöç.", newKeys:"", count:44 },
      ]},
    { id:"s09", n:9, tr:"9. Türkçe Ek & İkili Ritim", ko:"9. 터키어 접미사 리듬", en:"9. Turkish Suffix Rhythm",
      desc:{ tr:"-lar, -ler, -dan, -den, -yor gibi en sık Türkçe ek ritimleri.", ko:"가장 자주 쓰이는 터키어 어미·접미사 리듬 훈련.", en:"Build muscle memory on high-frequency Turkish suffixes." },
      acts:[{ id:"s09_s", kind:"suffix", tr:"9-1. Yüksek Frekanslı Ekler", ko:"9-1. 고빈도 접미사 연습", en:"9-1. Frequent Suffixes", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", count:24 }]},
    { id:"s10", n:10, bonus:true, tr:"10. ⭐ Bonus: Sayılar & Shift", ko:"10. ⭐ 보너스: 숫자 & Shift", en:"10. ⭐ Bonus: Numbers & Shift",
      desc:{ tr:"Mezuniyet zorunluluğu yok! İsteğe bağlı sayı ve büyük harf pratiği.", ko:"졸업 필수 제외 보너스 단계! 숫자와 대문자 연습.", en:"Optional bonus stage (excluded from graduation gate)." },
      acts:[
        { id:"s10_n", kind:"numbers", tr:"10-1. Üst Sıra Sayılar (0-9)", ko:"10-1. 숫자줄 (0-9)", en:"10-1. Number Row (0-9)", keys:"1234567890", newKeys:"1234567890", count:36 },
        { id:"s10_c", kind:"shift", tr:"10-2. Karşı El Shift Büyük Harf", ko:"10-2. 반대손 Shift 대문자", en:"10-2. Opposite-Hand Shift", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", count:20 },
      ]},
    { id:"s11", n:11, tr:"11. Günlük Türkçe Cümleler", ko:"11. 일상 터키어 문장", en:"11. Daily Turkish Sentences",
      desc:{ tr:"Gerçek günlük konuşma cümleleri ve atasözleriyle akıcılık.", ko:"실제 일상 회화 문장과 속담으로 자연스러운 흐름 익히기.", en:"Fluidity with natural Turkish daily sentences." },
      acts:[{ id:"s11_s", kind:"sentences", tr:"11-1. Günlük Cümle Akışı", ko:"11-1. 일상 문장 연습", en:"11-1. Daily Sentences", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", count:4 }]},
    { id:"s12", n:12, tr:"12. Uzun Paragraf Dayanıklılık", ko:"12. 긴 문단 지구력", en:"12. Paragraph Endurance",
      desc:{ tr:"Uzun metinlerde hız ve %97+ doğruluğu koruma pratiği.", ko:"긴 글에서도 속도와 97%+ 정확도를 유지하는 훈련.", en:"Sustain speed and accuracy over full paragraphs." },
      acts:[{ id:"s12_p", kind:"paragraph", tr:"12-1. Paragraf Akış Pratiği", ko:"12-1. 문단 지구력 연습", en:"12-1. Paragraph Flow", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", count:1 }]},
    { id:"s13", n:13, tr:"13. Bakmadan Sınav (1 / 3 / 5 Dk)", ko:"13. 블라인드 실전 시험 (1/3/5분)", en:"13. Blind Speed Exam (1/3/5m)",
      desc:{ tr:"Klavye gizli gerçek sınav simülasyonu. Mezuniyet ve Onur Listesi!", ko:"키보드 숨김 실전 시험! 졸업 인증 및 명예의 전당 등록!", en:"Keyboard-hidden timed exam for graduation & Hall of Fame!" },
      acts:[
        { id:"s13_1", kind:"exam", tr:"13-1. 1 Dakika Bakmadan Sınav", ko:"13-1. 1분 블라인드 시험", en:"13-1. 1-Min Blind Exam", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", sec:60, forceBlind:true },
        { id:"s13_3", kind:"exam", tr:"13-2. 3 Dakika Katiplik Sınavı", ko:"13-2. 3분 실전 시험", en:"13-2. 3-Min Official Exam", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", sec:180, forceBlind:true },
        { id:"s13_5", kind:"exam", tr:"13-3. 5 Dakika Dayanıklılık Sınavı", ko:"13-3. 5분 지구력 시험", en:"13-3. 5-Min Endurance Exam", keys:"abcçdefgğhıijklmnoöprsştuüvyz", newKeys:"", sec:300, forceBlind:true },
      ]},
  ];

  const BADGES = [
    ["first_session","🚀","İlk Adım","첫 걸음","First Step"],
    ["acc_98","🎯","Keskin Nişancı (%98+)","명사수 (98%+)","Sharpshooter (98%+)"],
    ["acc_100","💎","Kusursuz (%100)","퍼펙트 (100%)","Flawless (100%)"],
    ["cpm_150","⚡","150 V/dk Aşıldı","150타 돌파","150+ CPM"],
    ["cpm_250","🔥","250 V/dk Aşıldı","250타 돌파","250+ CPM"],
    ["cpm_350","🚀","350 V/dk Aşıldı","350타 돌파","350+ CPM"],
    ["cpm_400","👑","Üst %1 Usta (400+)","상위 1% 마스터 (400+)","Top 1% Master (400+)"],
    ["first_silver","🥈","İlk Gümüş Madalya","첫 은메달","First Silver"],
    ["first_gold","🥇","İlk Altın (Bakmadan)","첫 금메달 (블라인드)","First Gold (Blind)"],
    ["gold_5","🏅","5 Altın Madalya","금메달 5개","5 Gold Medals"],
    ["gold_12","🏆","12 Aşama Altın Mezun","12단계 전체 금메달","All 12 Stages Gold"],
    ["bonus_done","⭐","Sayı & Sembol Bonus","숫자·기호 보너스","Bonus Master"],
    ["tr_special","🇹🇷","Türkçe Özel Ustası","터키어 특수문자 마스터","TR Special Master"],
    ["sessions_10","📚","10 Oturum Tamamlandı","10회 연습 달성","10 Sessions"],
    ["sessions_50","🛡️","50 Oturum Azmi","50회 연습 달성","50 Sessions"],
    ["time_60m","⏱️","1 Saat Toplam Pratik","누적 1시간 연습","1 Hour Practiced"],
    ["daily_goal","📅","Günlük Hedef Tamam","일일 목표 달성","Daily Goal Hit"],
    ["first_game","🎮","İlk Mini Oyun","첫 미니게임","First Mini-Game"],
    ["game_combo_25","💥","Oyunda 25 Kombo","게임 25 콤보","25 Game Combo"],
    ["wordbook_add","📖","Kelime Defteri Kurucusu","단어장 등록","Wordbook Builder"],
  ];

  const NAV_TITLES = {
    home:       { tr:"Ana Sayfa", ko:"홈 대시보드", en:"Home Dashboard" },
    curriculum: { tr:"Önerilen Müfredat (13 Aşama)", ko:"추천 커리큘럼 (13단계)", en:"Curriculum (13 Stages)" },
    free:       { tr:"Serbest Pratik", ko:"자유 연습", en:"Free Practice" },
    games:      { tr:"Arcade Mini Oyunlar", ko:"아케이드 미니게임", en:"Arcade Mini-Games" },
    analytics:  { tr:"Analiz & 20 Başarı Rozeti", ko:"분석 & 20개 배지", en:"Analytics & 20 Badges" },
    wordbook:   { tr:"Kişisel Kelime Defteri", ko:"나만의 단어장", en:"Personal Wordbook" },
    hof:        { tr:"Canlı Onur Listesi", ko:"실시간 명예의 전당", en:"Live Hall of Fame" },
    settings:   { tr:"Ayarlar & Veritabanı Yedeği", ko:"설정 & DB 백업", en:"Settings & DB Backup" },
    session:    { tr:"Aktif Yazma Oturumu", ko:"타자 연습 세션", en:"Active Typing Session" },
  };

  function detectLang() {
    const nav = (navigator.language || "tr").toLowerCase();
    if (nav.startsWith("ko")) return "ko";
    if (nav.startsWith("en")) return "en";
    return "tr";
  }

  function defaultState() {
    return {
      lang: detectLang(),
      theme: "light",
      fontSize: 24,
      inputMode: "internal_tr_q",
      meaningMode: "en_ko",
      tier: "starter",
      soundFile: "audio/key_clack_abs.wav",
      volume: 80,
      muted: false,
      hideUnder95: true,
      profileName: "Guest",
      dailyGoalMin: 15,
      todayDate: new Date().toISOString().slice(0, 10),
      todaySec: 0,
      totalSec: 0,
      sessionsCount: 0,
      bestCpm: 0,
      accSum: 0,
      medals: {},       // actId -> { silver, gold, bestCpm, bestAcc }
      keyStats: {},     // char -> { ok, err }
      badges: [],
      mistakeWords: {}, // word -> count
      customWords: [],  // [{ w, m }]
      lastActId: "s01_l",
    };
  }

  let state = defaultState();
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) state = Object.assign(defaultState(), JSON.parse(raw));
  } catch (_) {}
  const todayStr = new Date().toISOString().slice(0, 10);
  if (state.todayDate !== todayStr) { state.todayDate = todayStr; state.todaySec = 0; }

  let cloudSyncTimer = null;
  function saveState() {
    state.updatedAt = Date.now();
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (_) {}
    scheduleCloudSave();
  }

  function scheduleCloudSave() {
    if (!window.KMCloud || !window.KMCloud.getUser()) return;
    const badge = $("cloud-sync-badge");
    if (badge) {
      badge.hidden = false;
      badge.textContent = state.lang === "ko" ? "🔄 Google DB 동기화 중..." : state.lang === "en" ? "🔄 Syncing Google DB..." : "🔄 Google DB Eşitleniyor...";
    }
    if (cloudSyncTimer) clearTimeout(cloudSyncTimer);
    cloudSyncTimer = setTimeout(() => {
      const u = window.KMCloud.getUser();
      if (u) {
        window.KMCloud.saveUserState(u.uid, state)
          .then(() => {
            if (badge) badge.textContent = state.lang === "ko" ? "✅ Google DB에 동기화됨" : state.lang === "en" ? "✅ Synced to Google DB" : "✅ Google DB Senkronize";
          })
          .catch(() => {});
      }
    }, 1400);
  }

  const GOOGLE_G_SVG = `<svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true" style="flex-shrink:0;"><path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17z"/><path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24z"/><path fill="#FBBC05" d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14z"/><path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96z"/></svg>`;

  function updateCloudUI(user) {
    const configured = window.KMCloud && window.KMCloud.isConfigured();
    const topBtn = $("btn-google-auth");
    const stLbl = $("cloud-status");
    const btnIn = $("btn-cloud-login");
    const btnSync = $("btn-cloud-sync");
    const btnOut = $("btn-cloud-logout");
    const badge = $("cloud-sync-badge");
    if (!configured) {
      topBtn.innerHTML = `${GOOGLE_G_SVG}<span>Google</span>`;
      if (badge) badge.hidden = true;
      stLbl.textContent = "Firebase config (docs/config.js) eklendiğinde otomatik aktif olur.";
      btnIn.hidden = false;
      btnSync.hidden = true;
      btnOut.hidden = true;
      return;
    }
    if (user) {
      const name = user.displayName || user.email || "Google";
      const avatar = user.photoURL
        ? `<img src="${escHtml(user.photoURL)}" alt="" style="width:16px;height:16px;border-radius:50%;object-fit:cover;">`
        : GOOGLE_G_SVG;
      topBtn.innerHTML = `${avatar}<span>${escHtml(name.split(" ")[0])}</span>`;
      if (badge) {
        badge.hidden = false;
        badge.textContent = state.lang === "ko" ? "✅ Google DB에 동기화됨" : state.lang === "en" ? "✅ Synced to Google DB" : "✅ Google DB Senkronize";
      }
      stLbl.textContent = `✅ Bağlı: ${name} — Otomatik bulut yedekleme & Onur Listesi aktif!`;
      btnIn.hidden = true;
      btnSync.hidden = false;
      btnOut.hidden = false;
    } else {
      const label = state.lang === "ko" ? "Google 로그인" : state.lang === "en" ? "Sign in with Google" : "Google Giriş";
      topBtn.innerHTML = `${GOOGLE_G_SVG}<span>${label}</span>`;
      if (badge) badge.hidden = true;
      stLbl.textContent = "Google hesabınızla giriş yaparak tüm verilerinizi bulutta eşitleyin.";
      btnIn.hidden = false;
      btnSync.hidden = true;
      btnOut.hidden = true;
    }
  }

  async function syncFromCloudOnLogin(user) {
    if (!user || !window.KMCloud) return;
    try {
      const remote = await window.KMCloud.loadUserState(user.uid);
      if (remote && remote.state) {
        const rState = remote.state;
        const localBetter = (state.sessionsCount || 0) > (rState.sessionsCount || 0) && (state.updatedAt || 0) > (remote.updatedAt || 0);
        if (!localBetter) {
          state = Object.assign(defaultState(), rState);
          if (state.profileName === "Guest" && user.displayName) state.profileName = user.displayName.slice(0, 24);
          try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); } catch (_) {}
          applyThemeAndPrefs();
          renderHome();
          renderCurriculum();
        } else {
          await window.KMCloud.saveUserState(user.uid, state);
        }
      } else {
        if (state.profileName === "Guest" && user.displayName) state.profileName = user.displayName.slice(0, 24);
        applyThemeAndPrefs();
        await window.KMCloud.saveUserState(user.uid, state);
      }
    } catch (_) {}
  }

  async function pushMyHallOfFame(cpm, acc, force) {
    const u = window.KMCloud && window.KMCloud.getUser();
    if (!u) return false;
    const golds = Object.values(state.medals).filter((m) => m.gold).length;
    try {
      return await window.KMCloud.submitHallOfFame(u.uid, {
        nickname: state.profileName || u.displayName || "Guest",
        tier: state.tier,
        cpm: cpm || state.bestCpm,
        acc: acc || (state.sessionsCount ? state.accSum / state.sessionsCount : 100),
        badges: state.badges.length,
        golds,
        force: !!force,
      });
    } catch (_) { return false; }
  }

  async function renderHallOfFame() {
    const tbody = $("hof-tbody");
    const status = $("hof-status");
    tbody.innerHTML = `<tr><td colspan="7" style="padding:12px;" class="muted">Yükleniyor...</td></tr>`;
    let rows = null;
    if (window.KMCloud && window.KMCloud.isConfigured()) {
      try { rows = await window.KMCloud.fetchHallOfFame(50); } catch (_) {}
      status.textContent = "☁️ Google Cloud Firestore canlı sıralaması (1 kullanıcı = 1 en iyi rekor)";
    } else {
      status.textContent = "ℹ️ Firebase config eklendiğinde canlı Google Cloud sıralaması aktif olur (şimdilik örnek liste).";
    }
    if (!rows || !rows.length) {
      try {
        const res = await fetch("data/leaderboard.json");
        if (res.ok) rows = await res.json();
      } catch (_) {}
    }
    if (!rows || !rows.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="padding:12px;" class="muted">Henüz kayıt yok. İlk rekoru siz kırın!</td></tr>`;
      return;
    }
    tbody.innerHTML = rows.map((r, i) => {
      const rank = i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : String(i + 1);
      const t = TIERS[r.tier] || TIERS.starter;
      const cpm = Math.round(Number(r.cpm) || 0);
      const wpm = (cpm / 5).toFixed(1);
      return `<tr style="border-bottom:1px solid var(--border);">
        <td style="padding:8px; font-weight:800;">${rank}</td>
        <td style="padding:8px; font-weight:700;">${escHtml(String(r.nickname || "Guest"))}</td>
        <td style="padding:8px;">${t.icon} ${L(t)}</td>
        <td style="padding:8px; font-weight:700;">${cpm} V/dk <span class="muted">(${wpm})</span></td>
        <td style="padding:8px;">${Number(r.acc || 0).toFixed(1)}%</td>
        <td style="padding:8px;">🏅 ${r.badges || 0}</td>
        <td style="padding:8px;" class="muted">${escHtml(String(r.date || ""))}</td>
      </tr>`;
    }).join("");
  }

  let corpus = { words: [], sentences: [] };
  let wordMap = new Map();
  let curScreen = "home";
  let selStageIdx = 0;
  let selActIdx = 0;

  // Web Audio Engine
  let audioCtx = null;
  const audioBuffers = new Map();
  async function loadSound(url) {
    if (!url || url === "silent") return null;
    if (audioBuffers.has(url)) return audioBuffers.get(url);
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const res = await fetch(url);
      if (!res.ok) return null;
      const buf = await audioCtx.decodeAudioData(await res.arrayBuffer());
      audioBuffers.set(url, buf);
      return buf;
    } catch (_) { return null; }
  }
  async function playSfx(isError) {
    if (state.muted || state.volume <= 0) return;
    const url = isError ? "audio/err_marimba_dip.wav" : state.soundFile;
    if (!url || url === "silent") return;
    const buf = await loadSound(url);
    if (!buf || !audioCtx) return;
    if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
    const src = audioCtx.createBufferSource();
    const gain = audioCtx.createGain();
    src.buffer = buf;
    gain.gain.value = (state.volume / 100) * (isError ? 0.75 : 0.9);
    src.connect(gain);
    gain.connect(audioCtx.destination);
    src.start(0);
  }

  // DOM helpers
  const $ = (id) => document.getElementById(id);
  function L(obj) { return obj[state.lang] || obj.tr || obj.en; }

  function applyThemeAndPrefs() {
    document.documentElement.setAttribute("data-theme", state.theme);
    document.documentElement.style.setProperty("--typing-font-size", state.fontSize + "px");
    $("top-lang").value = state.lang;
    $("set-lang").value = state.lang;
    $("set-theme").value = state.theme;
    $("btn-top-theme").textContent = state.theme === "dark" ? "☀️" : "🌙";
    $("set-fsz").value = state.fontSize;
    $("set-fsz-lbl").textContent = state.fontSize + "px";
    $("set-input").value = state.inputMode;
    $("set-meaning").value = state.meaningMode;
    $("set-tier").value = state.tier;
    $("set-sound").value = state.soundFile;
    $("set-vol").value = state.volume;
    $("set-vol-lbl").textContent = state.volume + "%";
    $("set-hide95").checked = !!state.hideUnder95;
    $("set-prof-name").value = state.profileName;
    $("sb-prof-name").textContent = state.profileName;
    $("set-daily-min").value = state.dailyGoalMin;
    $("btn-sb-mute").innerHTML = state.muted
      ? `<span>🔇</span><span class="sb-txt">${state.lang === "ko" ? "음소거" : state.lang === "en" ? "Muted" : "Sessiz"}</span>`
      : `<span>🔊</span><span class="sb-txt">${state.lang === "ko" ? "소리 켜짐" : state.lang === "en" ? "Sound On" : "Ses Açık"}</span>`;
    $("ctx-title").textContent = L(NAV_TITLES[curScreen] || NAV_TITLES.home);
  }

  function switchScreen(name) {
    if (curScreen === "games" && name !== "games") stopGame();
    if (curScreen === "session" && name !== "session") stopSessionTimer();
    curScreen = name;
    document.querySelectorAll(".screen").forEach((s) => s.classList.toggle("active", s.id === "scr-" + name));
    document.querySelectorAll(".nav-btn[data-screen]").forEach((b) => b.classList.toggle("active", b.dataset.screen === name));
    $("ctx-title").textContent = L(NAV_TITLES[name] || NAV_TITLES.home);
    if (name === "home") renderHome();
    if (name === "curriculum") renderCurriculum();
    if (name === "analytics") renderAnalytics();
    if (name === "wordbook") renderWordbook();
    if (name === "hof") renderHallOfFame();
  }

  // Keyboard builders
  function buildKeyboards() {
    const build = (containerSel, rowAttr, dataAttr, extraClass) => {
      KB_ROWS.forEach((row, rIdx) => {
        const el = document.querySelector(`${containerSel} [${rowAttr}="${rIdx}"]`);
        if (!el) return;
        el.innerHTML = "";
        row.forEach((ch) => {
          const sp = document.createElement("span");
          sp.className = "kb-key" + (extraClass ? " " + extraClass : "");
          sp.setAttribute(dataAttr, ch);
          sp.textContent = ch.toLocaleUpperCase("tr-TR");
          el.appendChild(sp);
        });
      });
    };
    build("#curr-preview-kb", "data-prow", "data-pch", "");
    build("#sess-kb", "data-srow", "data-sch", "lg");
    build("#heatmap-kb", "data-hrow", "data-hch", "");
  }

  // Corpus helpers
  function wordsForKeys(keyStr) {
    const allowed = new Set(keyStr.toLocaleLowerCase("tr-TR").split(""));
    return corpus.words.filter((o) => {
      const w = o.w.toLocaleLowerCase("tr-TR");
      if (w.length < 2) return false;
      for (const ch of w) if (!allowed.has(ch)) return false;
      return true;
    });
  }

  function buildDrillText(keyStr, newKeysStr, count) {
    const chars = Array.from(new Set(keyStr.split("")));
    const news = new Set((newKeysStr || "").split(""));
    const pool = [];
    chars.forEach((c) => { pool.push(c); if (news.has(c)) { pool.push(c); pool.push(c); } });
    const groups = [];
    let total = 0;
    while (total < count) {
      const glen = 3 + Math.floor(Math.random() * 3);
      let g = "";
      for (let i = 0; i < glen && total < count; i++) {
        g += pool[Math.floor(Math.random() * pool.length)];
        total++;
      }
      groups.push(g);
    }
    return groups.join(" ");
  }

  function generateActivityText(act) {
    if (act.kind === "drill") return buildDrillText(act.keys, act.newKeys, act.count || 42);
    if (act.kind === "numbers") return buildDrillText("1234567890", "1234567890", act.count || 36);
    if (act.kind === "punct") return "merhaba, nasılsın? iyi misin: evet! tamam; görüşürüz. saat 09:30, bugün hazır mısın? evet, hazırım!";
    if (act.kind === "suffix") {
      const stems = ["ev","yol","gün","iş","el","göz","söz","kitap","kalem","masa","okul","şehir","zaman","insan"];
      const sufs = ["lar","ler","dan","den","larım","lerim","larda","lerde","yor","yorum","acak","ecek","mış","miş"];
      const out = [];
      for (let i = 0; i < (act.count || 24); i++) {
        out.push(stems[i % stems.length] + sufs[(i * 3) % sufs.length]);
      }
      return out.join(" ");
    }
    if (act.kind === "shift") {
      const caps = ["Ankara","İstanbul","İzmir","Türkiye","Bursa","Antalya","Trabzon","Konya","Adana","Eskişehir","Gaziantep","Mersin","Samsun","Kayseri","Denizli","Muğla","Çanakkale","Şanlıurfa","Öğretmen","Üniversite"];
      return caps.slice(0, act.count || 20).join(" ");
    }
    if (act.kind === "sentences") {
      const pool = corpus.sentences.length ? corpus.sentences : DAILY_PHRASES;
      const picked = [];
      for (let i = 0; i < (act.count || 4); i++) picked.push(pool[(Math.floor(Math.random() * pool.length))]);
      return picked.join(" ");
    }
    if (act.kind === "paragraph" || act.kind === "exam") return EXAM_PASSAGE;
    // words
    const matched = wordsForKeys(act.keys || "abcçdefgğhıijklmnoöprsştuüvyz");
    if (!matched.length) return buildDrillText(act.keys || "asdfjklş", "", 40);
    const out = [];
    for (let i = 0; i < (act.count || 22); i++) {
      out.push(matched[Math.floor(Math.random() * matched.length)].w);
    }
    return out.join(" ");
  }

  // Stage & Medal helpers
  function stageStatus(stage) {
    let gold = 0, silver = 0;
    stage.acts.forEach((a) => {
      const m = state.medals[a.id];
      if (m && m.gold) gold++;
      if (m && m.silver) silver++;
    });
    return { gold, silver, total: stage.acts.length, allGold: gold === stage.acts.length };
  }

  function unlockBadge(id) {
    if (!state.badges.includes(id)) state.badges.push(id);
  }

  function evaluateBadges(cpm, acc, act) {
    unlockBadge("first_session");
    if (acc >= 98) unlockBadge("acc_98");
    if (acc >= 100) unlockBadge("acc_100");
    if (cpm >= 150) unlockBadge("cpm_150");
    if (cpm >= 250) unlockBadge("cpm_250");
    if (cpm >= 350) unlockBadge("cpm_350");
    if (cpm >= 400) unlockBadge("cpm_400");
    if (state.sessionsCount >= 10) unlockBadge("sessions_10");
    if (state.sessionsCount >= 50) unlockBadge("sessions_50");
    if (state.totalSec >= 3600) unlockBadge("time_60m");
    if (state.todaySec >= state.dailyGoalMin * 60) unlockBadge("daily_goal");
    const goldCount = Object.values(state.medals).filter((m) => m.gold).length;
    const silverCount = Object.values(state.medals).filter((m) => m.silver).length;
    if (silverCount >= 1) unlockBadge("first_silver");
    if (goldCount >= 1) unlockBadge("first_gold");
    if (goldCount >= 5) unlockBadge("gold_5");
    if (STAGES.filter((s) => !s.bonus).every((s) => stageStatus(s).allGold)) unlockBadge("gold_12");
    if (act && act.id && act.id.startsWith("s10_")) unlockBadge("bonus_done");
    if (act && act.id === "s08_p" && acc >= 96) unlockBadge("tr_special");
  }

  // 1. HOME RENDER
  function renderHome() {
    const t = TIERS[state.tier];
    $("home-welcome").textContent = state.lang === "ko"
      ? `${state.profileName}님, 환영합니다! (${t.icon} ${L(t)})`
      : state.lang === "en"
      ? `Welcome back, ${state.profileName}! (${t.icon} ${L(t)})`
      : `Hoş Geldiniz, ${state.profileName}! (${t.icon} ${L(t)})`;

    const doneMin = Math.floor(state.todaySec / 60);
    const pct = Math.min(100, Math.round((state.todaySec / (state.dailyGoalMin * 60)) * 100));
    $("home-goal-txt").textContent = `${doneMin} / ${state.dailyGoalMin} ${state.lang === "ko" ? "분" : state.lang === "en" ? "min" : "dk"} (${pct}%)`;
    $("home-goal-bar").style.width = pct + "%";

    const golds = Object.values(state.medals).filter((m) => m.gold).length;
    const avgAcc = state.sessionsCount ? (state.accSum / state.sessionsCount).toFixed(1) : "100.0";
    $("kpi-best-cpm").textContent = `${Math.round(state.bestCpm)} ${state.lang === "ko" ? "타" : "V/dk"}`;
    $("kpi-avg-acc").textContent = `${avgAcc}%`;
    $("kpi-golds").textContent = `🥇 ${golds}`;
    $("kpi-badges").textContent = `🏅 ${state.badges.length}/20`;

    // Weak keys
    const weak = getWeakKeys(5);
    if (!weak.length) {
      $("home-diag-txt").textContent = state.lang === "ko"
        ? "아직 키별 통계가 없습니다. 첫 레슨을 완료하면 취약키를 진단해 드립니다!"
        : state.lang === "en"
        ? "No key statistics yet. Complete your first lesson to see weak-key diagnosis!"
        : "Henüz yeterli veri yok. İlk dersinizi tamamlayın!";
    } else {
      $("home-diag-txt").innerHTML = weak.map((w) =>
        `<strong>${w.ch.toLocaleUpperCase("tr-TR")}</strong> (${w.acc.toFixed(0)}%)`
      ).join(" · ");
    }
  }

  function getWeakKeys(limit) {
    const arr = [];
    for (const [ch, st] of Object.entries(state.keyStats)) {
      const tot = st.ok + st.err;
      if (tot >= 3 && ALL_29.has(ch)) {
        const acc = (st.ok / tot) * 100;
        if (acc < 96) arr.push({ ch, acc, tot });
      }
    }
    arr.sort((a, b) => a.acc - b.acc);
    return arr.slice(0, limit || 6);
  }

  // 2. CURRICULUM RENDER
  function renderCurriculum() {
    document.querySelectorAll("#curr-tier-bar .tier-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tier === state.tier);
    });
    const reqStages = STAGES.filter((s) => !s.bonus);
    const doneStages = reqStages.filter((s) => stageStatus(s).allGold).length;
    const pct = Math.round((doneStages / reqStages.length) * 100);
    $("curr-prog-txt").textContent = `${doneStages} / ${reqStages.length} (${pct}%)`;
    $("curr-prog-bar").style.width = pct + "%";

    const sl = $("stage-list");
    sl.innerHTML = "";
    STAGES.forEach((st, idx) => {
      const s = stageStatus(st);
      const badge = st.bonus ? "⭐" : s.allGold ? "🥇" : s.silver > 0 ? "🥈" : "○";
      const li = document.createElement("li");
      li.className = "list-item" + (idx === selStageIdx ? " selected" : "");
      li.innerHTML = `<span>${badge} ${L(st)}</span><span class="muted" style="font-size:0.76rem;">${s.gold}/${s.total}</span>`;
      li.addEventListener("click", () => { selStageIdx = idx; selActIdx = 0; renderCurriculum(); });
      sl.appendChild(li);
    });

    const stage = STAGES[selStageIdx];
    const act = stage.acts[selActIdx] || stage.acts[0];
    const tier = TIERS[state.tier];
    $("curr-r-title").textContent = L(stage);
    $("curr-r-desc").textContent = L(stage.desc);
    $("curr-r-goal").textContent = stage.bonus
      ? `⭐ Bonus: ${tier.icon} ${L(tier)} (${Math.round(tier.cpm * 0.6)} V/dk · %95+)`
      : `🎯 ${tier.icon} ${L(tier)} Hedef: ${tier.cpm} V/dk · %${tier.acc}+ · Zayıf Tuş ≥%${tier.wk}`;
    const m = state.medals[act.id] || {};
    $("curr-r-medals").textContent =
      `🥈 ${m.silver ? "✅" : "⬜"} Görünür  →  🥇 ${m.gold ? "✅" : "⬜"} Bakmadan (Gizli)  |  En İyi: ${Math.round(m.bestCpm || 0)} V/dk · ${(m.bestAcc || 0).toFixed(1)}%`;

    // Target-key preview keyboard
    const scopeSet = new Set((act.keys || "").split(""));
    const newSet = new Set((act.newKeys || "").split(""));
    document.querySelectorAll("#curr-preview-kb [data-pch]").forEach((k) => {
      const ch = k.getAttribute("data-pch");
      k.classList.remove("scope-on", "scope-new");
      if (newSet.has(ch)) k.classList.add("scope-new");
      else if (scopeSet.has(ch)) k.classList.add("scope-on");
    });

    // Activity info & sample words
    if (act.kind === "words") {
      const matched = wordsForKeys(act.keys);
      const sample = matched.slice(0, 4).map((o) => o.w).join(", ");
      $("curr-act-info").textContent = `📚 ${matched.length} Türkçe kelime mevcut · Örnek: ${sample || "..."}`;
    } else {
      $("curr-act-info").textContent = `⌨️ Hedef tuşlar: ${(act.keys || "").split("").slice(0, 16).join(" ").toLocaleUpperCase("tr-TR")}${act.keys.length > 16 ? " ..." : ""}`;
    }

    const al = $("act-list");
    al.innerHTML = "";
    stage.acts.forEach((a, i) => {
      const am = state.medals[a.id] || {};
      const icon = am.gold ? "🥇" : am.silver ? "🥈" : "○";
      const li = document.createElement("li");
      li.className = "list-item" + (i === selActIdx ? " selected" : "");
      li.innerHTML = `<span>${icon} ${L(a)}</span><span class="muted" style="font-size:0.76rem;">${am.bestCpm ? Math.round(am.bestCpm) + " V/dk" : ""}</span>`;
      li.addEventListener("click", () => { selActIdx = i; renderCurriculum(); });
      li.addEventListener("dblclick", () => startActivitySession(stage, a));
      al.appendChild(li);
    });
  }

  // 5. ANALYTICS RENDER
  function renderAnalytics() {
    let lOk = 0, lTot = 0, rOk = 0, rTot = 0;
    document.querySelectorAll("#heatmap-kb [data-hch]").forEach((k) => {
      const ch = k.getAttribute("data-hch");
      const st = state.keyStats[ch];
      k.classList.remove("hm-master", "hm-good", "hm-mid", "hm-weak");
      if (st && st.ok + st.err > 0) {
        const tot = st.ok + st.err;
        const acc = (st.ok / tot) * 100;
        k.innerHTML = `${ch.toLocaleUpperCase("tr-TR")}<small>${acc.toFixed(0)}%</small>`;
        if (acc >= 98) k.classList.add("hm-master");
        else if (acc >= 95) k.classList.add("hm-good");
        else if (acc >= 90) k.classList.add("hm-mid");
        else k.classList.add("hm-weak");
        if (LEFT_KEYS.has(ch)) { lOk += st.ok; lTot += tot; }
        if (RIGHT_KEYS.has(ch)) { rOk += st.ok; rTot += tot; }
      } else {
        k.textContent = ch.toLocaleUpperCase("tr-TR");
      }
    });
    const lPct = lTot ? ((lOk / lTot) * 100).toFixed(1) + "%" : "—";
    const rPct = rTot ? ((rOk / rTot) * 100).toFixed(1) + "%" : "—";
    $("an-hand-bal").textContent = `✋ Sol El: ${lPct}  |  🤚 Sağ El: ${rPct}`;

    $("an-badge-cnt").textContent = `${state.badges.length}/20`;
    const bg = $("badge-grid");
    bg.innerHTML = "";
    BADGES.forEach(([id, icon, tr, ko, en]) => {
      const on = state.badges.includes(id);
      const div = document.createElement("div");
      div.className = "badge-card" + (on ? " unlocked" : "");
      const title = state.lang === "ko" ? ko : state.lang === "en" ? en : tr;
      div.innerHTML = `<div class="bt">${icon} ${title}</div><div class="bd">${on ? "✅ Kazanıldı" : "🔒 Kilitli"}</div>`;
      bg.appendChild(div);
    });
  }

  // 6. WORDBOOK RENDER
  function renderWordbook() {
    const el = $("wb-err-list");
    el.innerHTML = "";
    const entries = Object.entries(state.mistakeWords).sort((a, b) => b[1] - a[1]);
    if (!entries.length) {
      el.innerHTML = `<li class="list-item"><span class="muted">Henüz hata yapılan kelime yok.</span></li>`;
    } else {
      entries.slice(0, 40).forEach(([w, cnt]) => {
        const li = document.createElement("li");
        li.className = "list-item";
        li.innerHTML = `<span>${w}</span><span class="muted">${cnt} hata</span>`;
        el.appendChild(li);
      });
    }

    const cl = $("wb-custom-list");
    cl.innerHTML = "";
    if (!state.customWords.length) {
      cl.innerHTML = `<li class="list-item"><span class="muted">Henüz özel kelime eklenmedi.</span></li>`;
    } else {
      state.customWords.forEach((item, idx) => {
        const li = document.createElement("li");
        li.className = "list-item";
        li.innerHTML = `<span><strong>${item.w}</strong> <span class="muted">${item.m || ""}</span></span><button class="btn btn-sm" data-del="${idx}" type="button">✕</button>`;
        li.querySelector("[data-del]").addEventListener("click", () => {
          state.customWords.splice(idx, 1);
          saveState();
          renderWordbook();
        });
        cl.appendChild(li);
      });
    }
  }

  // 8. ACTIVE TYPING SESSION ENGINE
  let sess = null;
  let sessTimer = null;

  function stopSessionTimer() {
    if (sessTimer) { clearInterval(sessTimer); sessTimer = null; }
  }

  function startActivitySession(stage, act, overrideBlind) {
    state.lastActId = act.id;
    saveState();
    const m = state.medals[act.id] || {};
    const autoBlind = overrideBlind !== undefined ? overrideBlind : (act.forceBlind || (!!m.silver && !m.gold));
    const text = generateActivityText(act);
    startSession({
      title: L(act),
      text,
      stage,
      act,
      blind: autoBlind,
      timeLimitSec: act.sec || 0,
    });
  }

  function startSession(opts) {
    stopSessionTimer();
    const tier = TIERS[state.tier];
    sess = {
      title: opts.title,
      text: (opts.text || "").trim().replace(/\s+/g, " "),
      stage: opts.stage || null,
      act: opts.act || null,
      blind: !!opts.blind,
      timeLimitSec: opts.timeLimitSec || 0,
      pos: 0,
      ok: 0,
      err: 0,
      startedAt: 0,
      elapsedMs: 0,
      paused: false,
      finished: false,
      sessKeyStats: {},
      curWordHasErr: false,
      goalCpm: opts.stage && opts.stage.bonus ? Math.round(tier.cpm * 0.6) : tier.cpm,
      goalAcc: opts.stage && opts.stage.bonus ? 95.0 : tier.acc,
      goalWk: tier.wk,
    };
    $("sess-title").textContent = sess.title;
    $("sess-goal-pill").textContent = `🎯 ${sess.goalCpm} V/dk · %${sess.goalAcc}+`;
    $("res-card").hidden = true;
    $("pause-mask").hidden = true;
    updateBlindBtn();
    switchScreen("session");
    renderPrompt();
    updateSessionMetrics();
    $("prompt-box").focus();
  }

  function updateBlindBtn() {
    if (!sess) return;
    $("sess-kb").classList.toggle("hidden-kb", sess.blind);
    $("btn-sess-blind").textContent = sess.blind ? "🙈 Gizli (Altın)" : "👁 Görünür (Gümüş)";
  }

  function renderPrompt() {
    if (!sess) return;
    const t = sess.text;
    const i = sess.pos;
    const done = escHtml(t.slice(0, i));
    const cur = i < t.length ? escHtml(t[i] === " " ? "␣" : t[i]) : "";
    const rem = escHtml(t.slice(i + 1));
    $("prompt-box").innerHTML = `<span class="ch-ok">${done}</span>${cur ? `<span class="ch-cur">${cur}</span>` : ""}<span class="ch-rem">${rem}</span>`;
    $("sess-prog-fill").style.width = (t.length ? (i / t.length) * 100 : 0) + "%";

    // Highlight next key on session keyboard
    const targetCh = i < t.length ? t[i].toLocaleLowerCase("tr-TR") : "";
    document.querySelectorAll("#sess-kb [data-sch]").forEach((k) => {
      k.classList.toggle("target", k.getAttribute("data-sch") === targetCh);
    });

    // Live word meaning bar
    updateMeaningStrip();
  }

  function updateMeaningStrip() {
    const bar = $("sess-meaning");
    if (!sess || state.meaningMode === "off" || sess.pos >= sess.text.length) {
      bar.hidden = true;
      return;
    }
    const left = sess.text.lastIndexOf(" ", sess.pos) + 1;
    let right = sess.text.indexOf(" ", sess.pos);
    if (right === -1) right = sess.text.length;
    const word = sess.text.slice(left, right).replace(/[.,!?;:]/g, "").toLocaleLowerCase("tr-TR");
    const entry = wordMap.get(word);
    if (!entry) { bar.hidden = true; return; }
    const parts = [];
    if ((state.meaningMode === "en" || state.meaningMode === "en_ko") && entry.en) parts.push(`🇬🇧 ${entry.en}`);
    if ((state.meaningMode === "ko" || state.meaningMode === "en_ko") && entry.ko) parts.push(`🇰🇷 ${entry.ko}`);
    if (!parts.length) { bar.hidden = true; return; }
    bar.hidden = false;
    bar.textContent = `📖 ${entry.w}  —  ${parts.join("   |   ")}`;
  }

  function escHtml(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function updateSessionMetrics() {
    if (!sess) return;
    const ms = sess.startedAt && !sess.paused && !sess.finished
      ? sess.elapsedMs + (performance.now() - sess.startedAt)
      : sess.elapsedMs;
    const sec = Math.max(0, ms / 1000);
    const total = sess.ok + sess.err;
    const acc = total ? (sess.ok / total) * 100 : 100;
    const cpm = sec > 0.4 ? (sess.ok / sec) * 60 : 0;
    const wpm = cpm / 5;
    const hideSpd = state.hideUnder95 && total >= 5 && acc < 95 && !sess.finished;

    $("m-cpm").textContent = hideSpd ? "—" : Math.round(cpm);
    $("m-wpm").textContent = hideSpd ? "—" : wpm.toFixed(1);
    $("m-acc").textContent = acc.toFixed(1) + "%";
    const dispSec = sess.timeLimitSec ? Math.max(0, Math.ceil(sess.timeLimitSec - sec)) : Math.floor(sec);
    const mm = String(Math.floor(dispSec / 60)).padStart(2, "0");
    const ss = String(dispSec % 60).padStart(2, "0");
    $("m-err-time").textContent = `${sess.err} · ${mm}:${ss}`;

    if (sess.timeLimitSec && sec >= sess.timeLimitSec && !sess.finished) {
      finishSession();
    }
  }

  function togglePause() {
    if (!sess || sess.finished) return;
    if (!sess.paused) {
      if (sess.startedAt) { sess.elapsedMs += performance.now() - sess.startedAt; sess.startedAt = 0; }
      sess.paused = true;
      $("pause-mask").hidden = false;
    } else {
      sess.paused = false;
      sess.startedAt = performance.now();
      $("pause-mask").hidden = true;
      $("prompt-box").focus();
    }
  }

  function flashKey(ch, ok) {
    const el = document.querySelector(`#sess-kb [data-sch="${CSS.escape(ch.toLocaleLowerCase("tr-TR"))}"]`);
    if (!el) return;
    const cls = ok ? "hit-ok" : "hit-err";
    el.classList.add(cls);
    setTimeout(() => el.classList.remove(cls), 140);
  }

  function handleSessionKey(e) {
    if (!sess || curScreen !== "session" || sess.finished) return;
    if (e.key === "Escape") { e.preventDefault(); togglePause(); return; }
    if (sess.paused) {
      if (e.code === "Space") { e.preventDefault(); togglePause(); }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (["Shift","CapsLock","Tab","Control","Alt","Meta","Dead"].includes(e.key)) return;

    let typed = e.key;
    if (state.inputMode === "internal_tr_q" && TR_Q_MAP[e.code]) {
      const pair = TR_Q_MAP[e.code];
      typed = e.shiftKey ? pair[1] : pair[0];
    }
    if (typed.length !== 1) return;
    e.preventDefault();

    if (!sess.startedAt) {
      sess.startedAt = performance.now();
      sessTimer = setInterval(updateSessionMetrics, 200);
    }

    const expected = sess.text[sess.pos];
    const expLow = expected.toLocaleLowerCase("tr-TR");
    if (!state.keyStats[expLow]) state.keyStats[expLow] = { ok: 0, err: 0 };
    if (!sess.sessKeyStats[expLow]) sess.sessKeyStats[expLow] = { ok: 0, err: 0 };

    if (typed === expected) {
      sess.ok++;
      state.keyStats[expLow].ok++;
      sess.sessKeyStats[expLow].ok++;
      flashKey(expected, true);
      playSfx(false);

      // Track mistake word when finishing a word
      if (expected === " " || sess.pos === sess.text.length - 1) {
        if (sess.curWordHasErr) {
          const endIdx = expected === " " ? sess.pos : sess.pos + 1;
          const startIdx = sess.text.lastIndexOf(" ", endIdx - 1) + 1;
          const w = sess.text.slice(startIdx, endIdx).replace(/[.,!?;:]/g, "").toLocaleLowerCase("tr-TR");
          if (w.length >= 2) state.mistakeWords[w] = (state.mistakeWords[w] || 0) + 1;
          sess.curWordHasErr = false;
        }
      }

      sess.pos++;
      if (sess.pos >= sess.text.length) {
        if (sess.timeLimitSec) {
          sess.text += " " + EXAM_PASSAGE;
        } else {
          finishSession();
          return;
        }
      }
      renderPrompt();
    } else {
      sess.err++;
      sess.curWordHasErr = true;
      state.keyStats[expLow].err++;
      sess.sessKeyStats[expLow].err++;
      flashKey(expected, false);
      playSfx(true);
    }
    updateSessionMetrics();
  }

  function finishSession() {
    if (!sess || sess.finished) return;
    if (sess.startedAt) { sess.elapsedMs += performance.now() - sess.startedAt; sess.startedAt = 0; }
    sess.finished = true;
    stopSessionTimer();
    renderPrompt();
    updateSessionMetrics();

    const sec = Math.max(1, sess.elapsedMs / 1000);
    const tot = sess.ok + sess.err;
    const acc = tot ? (sess.ok / tot) * 100 : 100;
    const cpm = (sess.ok / sec) * 60;

    state.sessionsCount++;
    state.todaySec += Math.round(sec);
    state.totalSec += Math.round(sec);
    state.accSum += acc;
    if (cpm > state.bestCpm) state.bestCpm = cpm;

    // Weak keys in this session
    const weakList = [];
    for (const [ch, st] of Object.entries(sess.sessKeyStats)) {
      const n = st.ok + st.err;
      if (n >= 2 && ALL_29.has(ch)) {
        const kacc = (st.ok / n) * 100;
        if (kacc < sess.goalWk) weakList.push(`${ch.toLocaleUpperCase("tr-TR")} (${kacc.toFixed(0)}%)`);
      }
    }

    const passed = cpm >= sess.goalCpm && acc >= sess.goalAcc && weakList.length === 0;
    let medalMsg = "";
    if (sess.act && sess.act.id) {
      const prev = state.medals[sess.act.id] || { silver: false, gold: false, bestCpm: 0, bestAcc: 0 };
      prev.bestCpm = Math.max(prev.bestCpm || 0, cpm);
      prev.bestAcc = Math.max(prev.bestAcc || 0, acc);
      if (passed) {
        if (sess.blind) { prev.gold = true; prev.silver = true; medalMsg = "🥇 Altın Madalya (Bakmadan) Kazanıldı!"; }
        else { prev.silver = true; medalMsg = "🥈 Gümüş Madalya Kazanıldı! Şimdi Bakmadan (Altın) deneyin."; }
      }
      state.medals[sess.act.id] = prev;
    }

    evaluateBadges(cpm, acc, sess.act);
    saveState();
    if (window.KMCloud && window.KMCloud.getUser()) {
      window.KMCloud.saveUserState(window.KMCloud.getUser().uid, state).catch(() => {});
      pushMyHallOfFame(cpm, acc, false);
    }

    $("res-card").hidden = false;
    $("res-title").textContent = passed
      ? (medalMsg || "✅ Hedefe Ulaşıldı! Harika İş!")
      : "🔁 Hedefe Çok Yaklaştın — Tekrar Pratik Önerilir";
    $("res-detail").textContent =
      `Hız: ${Math.round(cpm)} V/dk (${(cpm / 5).toFixed(1)} WPM)  |  Doğruluk: ${acc.toFixed(1)}%  |  Hata: ${sess.err}  |  Hedef: ${sess.goalCpm} V/dk · %${sess.goalAcc}+`;
    $("res-weak").textContent = weakList.length
      ? `⚠️ Hedef Altı Zayıf Tuşlar (<%${sess.goalWk}): ${weakList.join(", ")}`
      : "✅ Tüm tuşlar hedef doğruluk oranını geçti!";

    $("btn-res-retry").textContent = passed && !sess.blind ? "🥇 Bakmadan (Altın) Dene" : "🔁 Tekrar Pratik Yap";
    const cfg = window.SITE_CONFIG || {};
    const repo = cfg.githubRepo || "sunq2744/TurkishTyping";
    const title = encodeURIComponent(`[Hall of Fame] ${state.profileName} - ${Math.round(cpm)} CPM (${acc.toFixed(1)}%)`);
    const body = encodeURIComponent(`- Nickname: ${state.profileName}\n- Tier: ${state.tier}\n- Speed: ${Math.round(cpm)} CPM (${(cpm/5).toFixed(1)} WPM)\n- Accuracy: ${acc.toFixed(1)}%\n- Mode: Web Edition (${sess.title})`);
    $("btn-res-hof").href = `https://github.com/${repo}/issues/new?title=${title}&body=${body}`;
  }

  // 4. PLAYABLE CANVAS MINI-GAMES (Balloon Pop & Falling Words)
  let game = null;
  let gameRaf = 0;

  function stopGame() {
    if (gameRaf) { cancelAnimationFrame(gameRaf); gameRaf = 0; }
    game = null;
  }

  function startGame(mode) {
    stopGame();
    unlockBadge("first_game");
    saveState();
    const cv = $("game-canvas");
    game = {
      mode,
      w: cv.width,
      h: cv.height,
      score: 0,
      combo: 0,
      lives: 3,
      items: [],
      typed: "",
      lastSpawn: 0,
      lastTs: performance.now(),
      over: false,
    };
    $("g-hint").textContent = mode === "balloon"
      ? "🎈 Yükselen harfe basıp balonu patlatın!"
      : "🌧️ Düşen Türkçe kelimeyi yazın!";
    updateGameHud();
    gameRaf = requestAnimationFrame(gameLoop);
  }

  function updateGameHud() {
    if (!game) return;
    $("g-score").textContent = game.score;
    $("g-combo").textContent = game.combo;
    $("g-lives").textContent = "❤️".repeat(Math.max(0, game.lives)) || "💀";
  }

  function spawnGameItem() {
    if (!game) return;
    if (game.mode === "balloon") {
      const letters = "asdfjklşiqweruıopğüzxcvbnmöç";
      const ch = letters[Math.floor(Math.random() * letters.length)];
      game.items.push({
        text: ch,
        x: 55 + Math.random() * (game.w - 110),
        y: game.h + 24,
        vy: -(48 + Math.min(80, game.score * 0.45)),
        r: 24,
        color: `hsl(${Math.floor(Math.random() * 360)}, 75%, 54%)`,
      });
    } else {
      const pool = corpus.words.filter((o) => o.w.length >= 3 && o.w.length <= 7);
      const w = pool.length ? pool[Math.floor(Math.random() * pool.length)].w : "türkçe";
      game.items.push({
        text: w,
        matched: 0,
        x: 70 + Math.random() * (game.w - 180),
        y: -14,
        vy: 34 + Math.min(60, game.score * 0.25),
      });
    }
  }

  function gameLoop(ts) {
    if (!game) return;
    const dt = Math.min(0.08, (ts - game.lastTs) / 1000);
    game.lastTs = ts;
    const cv = $("game-canvas");
    const ctx = cv.getContext("2d");
    const dark = state.theme === "dark";
    ctx.fillStyle = dark ? "#151b29" : "#f1f5f9";
    ctx.fillRect(0, 0, game.w, game.h);

    if (!game.over) {
      const interval = game.mode === "balloon" ? 1150 : 2100;
      if (ts - game.lastSpawn > interval) {
        spawnGameItem();
        game.lastSpawn = ts;
      }
      for (let i = game.items.length - 1; i >= 0; i--) {
        const it = game.items[i];
        it.y += it.vy * dt;
        const missed = game.mode === "balloon" ? it.y < -28 : it.y > game.h + 16;
        if (missed) {
          game.items.splice(i, 1);
          game.lives--;
          game.combo = 0;
          playSfx(true);
          updateGameHud();
          if (game.lives <= 0) game.over = true;
        }
      }
    }

    // Draw items
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    game.items.forEach((it) => {
      if (game.mode === "balloon") {
        ctx.beginPath();
        ctx.arc(it.x, it.y, it.r, 0, Math.PI * 2);
        ctx.fillStyle = it.color;
        ctx.fill();
        ctx.fillStyle = "#fff";
        ctx.font = "bold 20px Inter, sans-serif";
        ctx.fillText(it.text.toLocaleUpperCase("tr-TR"), it.x, it.y);
      } else {
        ctx.font = "bold 19px 'JetBrains Mono', monospace";
        const tw = ctx.measureText(it.text).width + 20;
        ctx.fillStyle = dark ? "#1e293b" : "#ffffff";
        ctx.strokeStyle = it.matched > 0 ? "#3b82f6" : (dark ? "#334155" : "#cbd5e1");
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(it.x - tw / 2, it.y - 16, tw, 32, 8);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = dark ? "#f8fafc" : "#0f172a";
        ctx.fillText(it.text, it.x, it.y);
      }
    });

    if (game.over) {
      ctx.fillStyle = "rgba(15,23,42,0.72)";
      ctx.fillRect(0, 0, game.w, game.h);
      ctx.fillStyle = "#fff";
      ctx.font = "bold 28px Inter, sans-serif";
      ctx.fillText(`Oyun Bitti! Skor: ${game.score}`, game.w / 2, game.h / 2 - 12);
      ctx.font = "16px Inter, sans-serif";
      ctx.fillText("Yukarıdan tekrar başlatabilirsiniz.", game.w / 2, game.h / 2 + 22);
      return;
    }
    gameRaf = requestAnimationFrame(gameLoop);
  }

  function handleGameKey(e) {
    if (!game || game.over || curScreen !== "games") return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    let ch = e.key;
    if (state.inputMode === "internal_tr_q" && TR_Q_MAP[e.code]) ch = TR_Q_MAP[e.code][0];
    if (ch.length !== 1) return;
    ch = ch.toLocaleLowerCase("tr-TR");
    e.preventDefault();

    if (game.mode === "balloon") {
      const idx = game.items.findIndex((it) => it.text === ch);
      if (idx >= 0) {
        game.items.splice(idx, 1);
        game.combo++;
        game.score += 10 + game.combo;
        playSfx(false);
        if (game.combo >= 25) { unlockBadge("game_combo_25"); saveState(); }
      } else {
        game.combo = 0;
        playSfx(true);
      }
    } else {
      // Match falling word
      let target = game.items.find((it) => it.matched > 0 && it.text[it.matched] === ch);
      if (!target) target = game.items.find((it) => it.matched === 0 && it.text[0] === ch);
      if (target) {
        target.matched++;
        playSfx(false);
        if (target.matched >= target.text.length) {
          game.items = game.items.filter((it) => it !== target);
          game.combo++;
          game.score += target.text.length * 10;
          if (game.combo >= 25) { unlockBadge("game_combo_25"); saveState(); }
        }
      } else {
        game.combo = 0;
        playSfx(true);
      }
    }
    updateGameHud();
  }

  // Wire all events
  function bindEvents() {
    // Sidebar navigation
    document.querySelectorAll(".nav-btn[data-screen]").forEach((btn) => {
      btn.addEventListener("click", () => switchScreen(btn.dataset.screen));
    });
    $("btn-sb-toggle").addEventListener("click", () => $("sidebar").classList.toggle("collapsed"));
    $("btn-sb-mute").addEventListener("click", () => { state.muted = !state.muted; saveState(); applyThemeAndPrefs(); });
    $("btn-sb-profile").addEventListener("click", () => {
      switchScreen("settings");
      document.querySelector('#set-tabs [data-stab="profile"]').click();
    });

    // Top bar
    const doGoogleLogin = async () => {
      if (!window.KMCloud || !window.KMCloud.isConfigured()) {
        alert("☁️ Google Cloud / Firebase ayarı (docs/config.js) henüz eklenmedi.\n\nAyarlar → Profil sekmesinden JSON yedekleme/yüklemeyi hemen kullanabilirsiniz!");
        return;
      }
      if (window.KMCloud.getUser()) {
        switchScreen("settings");
        document.querySelector('#set-tabs [data-stab="profile"]').click();
        return;
      }
      try { await window.KMCloud.signInWithGoogle(); } catch (err) {
        if (err && err.code !== "auth/popup-closed-by-user") alert("Giriş hatası: " + (err.message || err));
      }
    };
    $("btn-google-auth").addEventListener("click", doGoogleLogin);
    $("btn-cloud-login").addEventListener("click", doGoogleLogin);
    $("btn-cloud-sync").addEventListener("click", async () => {
      const u = window.KMCloud && window.KMCloud.getUser();
      if (!u) return;
      await window.KMCloud.saveUserState(u.uid, state);
      await pushMyHallOfFame(state.bestCpm, state.sessionsCount ? state.accSum / state.sessionsCount : 100, false);
      alert("✅ Bulut yedeği ve Onur Listesi güncellendi!");
    });
    $("btn-cloud-logout").addEventListener("click", () => window.KMCloud && window.KMCloud.signOut());
    $("btn-hof-refresh").addEventListener("click", () => renderHallOfFame());
    $("btn-hof-sync-me").addEventListener("click", async () => {
      if (!window.KMCloud || !window.KMCloud.isConfigured()) { doGoogleLogin(); return; }
      if (!window.KMCloud.getUser()) { await doGoogleLogin(); return; }
      if (!state.bestCpm) { alert("Önce en az bir pratik oturumu tamamlayın!"); return; }
      const ok = await pushMyHallOfFame(state.bestCpm, state.sessionsCount ? state.accSum / state.sessionsCount : 100, true);
      if (ok) { alert("🏆 Rekorunuz Canlı Onur Listesine eklendi!"); renderHallOfFame(); }
    });
    $("top-lang").addEventListener("change", (e) => { state.lang = e.target.value; saveState(); applyThemeAndPrefs(); renderHome(); renderCurriculum(); });
    $("btn-top-theme").addEventListener("click", () => { state.theme = state.theme === "dark" ? "light" : "dark"; saveState(); applyThemeAndPrefs(); });

    // Home quick actions
    $("btn-home-resume").addEventListener("click", () => {
      for (const st of STAGES) {
        const a = st.acts.find((x) => x.id === state.lastActId);
        if (a) { startActivitySession(st, a); return; }
      }
      startActivitySession(STAGES[0], STAGES[0].acts[0]);
    });
    $("btn-home-weak").addEventListener("click", () => {
      const weak = getWeakKeys(6);
      const keys = weak.length ? weak.map((w) => w.ch).join("") : "ğüşiöç";
      startSession({ title: "🩺 Zayıf Tuş Odak Pratiği", text: buildDrillText(keys, keys, 48), blind: false });
    });
    document.querySelectorAll("[data-pack]").forEach((b) => {
      b.addEventListener("click", () => {
        const p = b.dataset.pack;
        if (p === "proverbs") startSession({ title: "📜 Türkçe Atasözleri", text: PROVERBS.slice(0, 5).join(" "), blind: false });
        if (p === "daily") startSession({ title: "💬 Günlük Konuşma", text: DAILY_PHRASES.slice(0, 5).join(" "), blind: false });
        if (p === "exam3m") startActivitySession(STAGES[12], STAGES[12].acts[1], true);
      });
    });

    // Curriculum controls
    document.querySelectorAll("#curr-tier-bar .tier-btn").forEach((b) => {
      b.addEventListener("click", () => { state.tier = b.dataset.tier; saveState(); applyThemeAndPrefs(); renderCurriculum(); });
    });
    document.querySelectorAll("[data-ctab]").forEach((b) => {
      b.addEventListener("click", () => {
        document.querySelectorAll("[data-ctab]").forEach((x) => x.classList.toggle("active", x === b));
        ["core","precision","special"].forEach((t) => { $("ctab-" + t).hidden = t !== b.dataset.ctab; });
      });
    });
    $("btn-curr-start").addEventListener("click", () => {
      const st = STAGES[selStageIdx];
      startActivitySession(st, st.acts[selActIdx] || st.acts[0]);
    });
    document.querySelectorAll("[data-prec]").forEach((b) => {
      b.addEventListener("click", () => {
        const k = b.dataset.prec;
        const map = {
          confusions: { title:"Türkçe Karışan Çiftler", kind:"drill", keys:"ıiğüöçşs", newKeys:"ıiğüöçş", count:48 },
          suffixes:   { title:"Türkçe Ek Ritimleri", kind:"suffix", keys:"abcçdefgğhıijklmnoöprsştuüvyz", count:24 },
          reach:      { title:"Temel Sıra Dönüşü", kind:"drill", keys:"frfjujşğşkökdedsds", newKeys:"rğuö", count:46 },
          lpinky:     { title:"Sol Serçe & Yüzük", kind:"drill", keys:"qazwsx", newKeys:"qaz", count:44 },
          rpinky:     { title:"Sağ Serçe & Yüzük", kind:"drill", keys:"pğüşi.", newKeys:"ğüşi", count:44 },
          shift:      { title:"Karşı El Shift Büyük Harf", kind:"shift", keys:"abcçdefgğhıijklmnoöprsştuüvyz", count:20 },
          numbers:    { title:"Üst Sıra Sayılar", kind:"numbers", keys:"1234567890", count:40 },
          punct:      { title:"Temel Noktalama", kind:"punct", keys:".,:;!?", count:40 },
        };
        const a = map[k];
        if (a) startSession({ title: a.title, text: generateActivityText(a), blind: false });
      });
    });

    // Free practice
    $("btn-free-start").addEventListener("click", () => {
      const custom = $("free-custom-text").value.trim();
      if (custom) { startSession({ title: "✍️ Özel Metin Pratiği", text: custom, blind: false }); return; }
      const scopes = {
        full: "abcçdefgğhıijklmnoöprsştuüvyz",
        home: "asdfghjklşi",
        home_top: "asdfghjklşiqwertyuıopğü",
        home_bottom: "asdfghjklşizxcvbnmöç.",
        center6: "tyghbn",
        tr_pairs: "ıiğüöçşs",
        left_hand: "qwertasdfgzxcvb",
        right_hand: "yuıopğühjklşinmöç.",
      };
      const kind = $("free-kind").value;
      const count = Math.max(10, Math.min(100, parseInt($("free-count").value, 10) || 24));
      const act = { kind, keys: scopes[$("free-scope").value] || scopes.full, newKeys: "", count };
      startSession({ title: "✍️ Serbest Pratik", text: generateActivityText(act), blind: false });
    });

    // Mini-games
    $("btn-game-balloon").addEventListener("click", () => startGame("balloon"));
    $("btn-game-falling").addEventListener("click", () => startGame("falling"));
    $("btn-game-stop").addEventListener("click", () => stopGame());

    // Wordbook
    $("btn-wb-add").addEventListener("click", () => {
      const w = $("wb-in-word").value.trim();
      if (!w) return;
      state.customWords.push({ w, m: $("wb-in-meaning").value.trim() });
      $("wb-in-word").value = "";
      $("wb-in-meaning").value = "";
      unlockBadge("wordbook_add");
      saveState();
      renderWordbook();
    });
    $("btn-wb-prac-err").addEventListener("click", () => {
      const ws = Object.keys(state.mistakeWords).slice(0, 20);
      if (!ws.length) return;
      startSession({ title: "⚠️ Hatalı Kelimeler Pratiği", text: ws.concat(ws).slice(0, 24).join(" "), blind: false });
    });
    $("btn-wb-prac-custom").addEventListener("click", () => {
      if (!state.customWords.length) return;
      const ws = state.customWords.map((x) => x.w);
      startSession({ title: "📖 Kişisel Kelime Defteri", text: ws.concat(ws).slice(0, 24).join(" "), blind: false });
    });

    // Settings 4-tab switcher & controls
    document.querySelectorAll("#set-tabs .inner-tab").forEach((b) => {
      b.addEventListener("click", () => {
        document.querySelectorAll("#set-tabs .inner-tab").forEach((x) => x.classList.toggle("active", x === b));
        ["display","keyboard","audio","profile"].forEach((t) => { $("stab-" + t).hidden = t !== b.dataset.stab; });
      });
    });
    $("set-lang").addEventListener("change", (e) => { state.lang = e.target.value; saveState(); applyThemeAndPrefs(); });
    $("set-theme").addEventListener("change", (e) => { state.theme = e.target.value; saveState(); applyThemeAndPrefs(); });
    $("set-fsz").addEventListener("input", (e) => { state.fontSize = Number(e.target.value); saveState(); applyThemeAndPrefs(); });
    $("set-input").addEventListener("change", (e) => { state.inputMode = e.target.value; saveState(); });
    $("set-meaning").addEventListener("change", (e) => { state.meaningMode = e.target.value; saveState(); });
    $("set-tier").addEventListener("change", (e) => { state.tier = e.target.value; saveState(); applyThemeAndPrefs(); });
    $("set-sound").addEventListener("change", (e) => { state.soundFile = e.target.value; saveState(); playSfx(false); });
    $("btn-set-prev-key").addEventListener("click", () => playSfx(false));
    $("set-vol").addEventListener("input", (e) => { state.volume = Number(e.target.value); saveState(); applyThemeAndPrefs(); });
    $("set-hide95").addEventListener("change", (e) => { state.hideUnder95 = e.target.checked; saveState(); });
    $("btn-save-prof").addEventListener("click", () => {
      state.profileName = $("set-prof-name").value.trim() || "Guest";
      saveState();
      applyThemeAndPrefs();
    });
    $("set-daily-min").addEventListener("change", (e) => {
      state.dailyGoalMin = Math.max(5, Math.min(120, parseInt(e.target.value, 10) || 15));
      saveState();
    });
    $("btn-exp-json").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `keyboard-master-tr-backup-${todayStr}.json`;
      a.click();
    });
    $("btn-imp-json").addEventListener("click", () => $("file-imp-json").click());
    $("file-imp-json").addEventListener("change", (e) => {
      const f = e.target.files && e.target.files[0];
      if (!f) return;
      const r = new FileReader();
      r.onload = () => {
        try {
          state = Object.assign(defaultState(), JSON.parse(String(r.result)));
          saveState();
          applyThemeAndPrefs();
          renderHome();
          alert("✅ Yedek başarıyla yüklendi!");
        } catch (_) { alert("❌ Geçersiz yedek dosyası."); }
      };
      r.readAsText(f);
    });

    // Active session controls
    $("btn-sess-back").addEventListener("click", () => switchScreen("curriculum"));
    $("btn-sess-blind").addEventListener("click", () => { if (!sess) return; sess.blind = !sess.blind; updateBlindBtn(); $("prompt-box").focus(); });
    $("btn-sess-pause").addEventListener("click", () => togglePause());
    $("btn-sess-resume").addEventListener("click", () => togglePause());
    $("btn-sess-restart").addEventListener("click", () => {
      if (!sess) return;
      if (sess.stage && sess.act) startActivitySession(sess.stage, sess.act, sess.blind);
      else startSession({ title: sess.title, text: sess.text, blind: sess.blind, timeLimitSec: sess.timeLimitSec });
    });
    $("btn-res-retry").addEventListener("click", () => {
      if (!sess) return;
      const nextBlind = sess.act && state.medals[sess.act.id] && state.medals[sess.act.id].silver && !state.medals[sess.act.id].gold;
      if (sess.stage && sess.act) startActivitySession(sess.stage, sess.act, !!nextBlind);
      else startSession({ title: sess.title, text: sess.text, blind: sess.blind });
    });
    $("btn-res-next").addEventListener("click", () => {
      if (!sess || !sess.stage) { switchScreen("curriculum"); return; }
      const sIdx = STAGES.indexOf(sess.stage);
      const aIdx = sess.stage.acts.indexOf(sess.act);
      if (aIdx >= 0 && aIdx + 1 < sess.stage.acts.length) {
        selStageIdx = sIdx; selActIdx = aIdx + 1;
        startActivitySession(STAGES[sIdx], STAGES[sIdx].acts[aIdx + 1]);
      } else if (sIdx >= 0 && sIdx + 1 < STAGES.length) {
        selStageIdx = sIdx + 1; selActIdx = 0;
        startActivitySession(STAGES[sIdx + 1], STAGES[sIdx + 1].acts[0]);
      } else {
        switchScreen("curriculum");
      }
    });

    window.addEventListener("keydown", (e) => {
      if (curScreen === "session") handleSessionKey(e);
      else if (curScreen === "games") handleGameKey(e);
    });
  }

  // Boot
  async function init() {
    buildKeyboards();
    bindEvents();
    applyThemeAndPrefs();
    try {
      const res = await fetch("data/web_corpus.json");
      if (res.ok) {
        corpus = await res.json();
        (corpus.words || []).forEach((o) => wordMap.set(o.w.toLocaleLowerCase("tr-TR"), o));
      }
    } catch (_) {}
    renderHome();
    renderCurriculum();
    updateCloudUI(null);
    if (window.KMCloud && window.KMCloud.isConfigured()) {
      window.KMCloud.onAuthChange((user) => {
        updateCloudUI(user);
        if (user) syncFromCloudOnLogin(user);
      });
      window.KMCloud.ensureInit().then(async () => {
        window.KMCloud.trackVisit("play");
        try {
          const [settings, notices] = await Promise.all([
            window.KMCloud.fetchSiteSettings().catch(() => null),
            window.KMCloud.fetchAnnouncements(5).catch(() => []),
          ]);
          const pinned = (notices || []).find((n) => n.pinned);
          const txt = (settings && settings.customBanner) || (pinned ? `📢 ${pinned.title}${pinned.body ? " — " + pinned.body : ""}` : "");
          if (txt && $("play-banner")) {
            $("play-banner").textContent = txt;
            $("play-banner").hidden = false;
          }
        } catch (_) {}
      });
    }
  }

  init();
})();
