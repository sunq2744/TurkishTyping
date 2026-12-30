(function () {
  const cfg = window.SITE_CONFIG || {};
  const repoPath = `${cfg.GITHUB_OWNER || "YOUR_GITHUB_USERNAME"}/${cfg.GITHUB_REPO || "TurkishTyping"}`;
  const repoUrl = `https://github.com/${repoPath}`;
  const isConfigured = cfg.GITHUB_OWNER && cfg.GITHUB_OWNER !== "YOUR_GITHUB_USERNAME";

  const I18N = {
    tr: {
      nav_features: "Özellikler",
      nav_science: "Bilimsel Tasarım",
      nav_hof: "Onur Listesi",
      nav_guide: "Rehber",
      nav_community: "Hata & Öneri",
      nav_creator: "Geliştiriciden",
      nav_support: "Destek Ol",
      nav_play: "Web'de Dene",
      hero_tag: "✨ Web Sürümü Ücretsiz · Desktop Pro Yakında (Windows 10/11)",
      btn_play_web: "İndirmeden Web'de Ücretsiz Dene",
      btn_download: "Desktop Pro (Yakında)",
      hero_meta: "Web sürümü %100 ücretsiz · Desktop Pro (60 ASMR ses · 5 mini oyun · çevrimdışı) çok yakında mağazada!",
      pro_notice_t: "💎 Desktop Pro Sürümü Hazırlanıyor:",
      pro_notice_d: "Ücretsiz Web sürümünü hemen tarayıcıda deneyebilirsiniz! 60 ASMR ses, 5 mini oyun ve tam çevrimdışı kayıt özellikli Windows Pro sürümü yakında Microsoft Store / Steam üzerinden yayınlanacaktır.",
      hero_title: "Türkçe Q Klavyede Bakmadan, Hızlı ve Keyifle Yazın",
      hero_lead: "13 aşamalı bilimsel on parmak müfredatı, 60 psikolojik olarak rahatlatıcı ASMR tuş & hata sesi, gümüş/altın madalya kilit sistemi ve 20 başarı rozetiyle klavyeye bakmadan yazmayı kalıcı olarak öğrenin.",
      btn_play_web: "İndirmeden Web'de Hemen Kullan",
      btn_preview_page: "🖼️ Ekran Önizleme (6 Görsel)",
      btn_all_previews: "🖼️ Tüm 6 Ekran Görüntüsünü Büyük İncele (60 Ses · Oyunlar · Karanlık Mod) →",
      btn_download: "Windows İçin İndir",
      btn_view_hof: "🏆 Onur Listesini Gör",
      btn_report_bug: "🐛 Hata Bildir / Öneri",
      hero_meta: "Kurulum gerektirmez · Hesap zorunluluğu yok · 14 arayüz dili · Türkçe Q (ISO & ANSI) tam destek",
      cap_home: "Günlük Hedef, İlerleme ve Kişisel Teşhis Paneli",
      cap_curr: "13 Aşamalı Kademeli Müfredat & Canlı Tuş Önizlemesi",
      cap_word: "Göz Sabitli Gerçek Türkçe Kelime Pratiği & Otomatik Gizli Mod",
      feat_title: "Neden Keyboard Master TR?",
      feat_sub: "Sadece hız değil; bilimsel motor öğrenme ilkeleriyle hatasız kör yazım kazandırır.",
      f1_t: "🎯 5 Seviye & Madalya Kilit Sistemi",
      f1_d: "Başlangıç(80 V/dk), Temel(130), Orta(220), İleri(300) ve İlk %1 Usta(400 V/dk). Önce görerek Gümüş 🥈, sonra bakmadan Altın 🥇 madalya kazanın.",
      f2_t: "🎹 60 Psikoakustik ASMR Ses",
      f2_d: "ABS Clack, Çakıl Taşı, Mahjong, Krem POM gibi 30 tuş sesi ve Marimba, Kalimba, Çelesta gibi kulağı yormayan 30 hata sesi + bağımsız ses ayarı.",
      f3_t: "🛡️ Zayıf Tuş ≥%95 Koruması",
      f3_d: "Genel ortalama yüksek olsa bile tek bir tuş (ör. ğ, ü, ş, ı) %95 altındaysa sizi uyarır; gerçek kas hafızası oturmadan bir sonraki aşamaya geçmez.",
      f4_t: "🧩 Kademeli Birleşik Müfredat",
      f4_d: "Orta Sıra(Sol 4→Sağ 4→8) → Merkez TYGHBN → Orta+Üst → Orta+Alt → Türkçe Özel Çiftler(İ/I Ö/O Ü/U Ç/C Ş/S Ğ/G) sırasıyla tam simetrik eğitim.",
      f5_t: "🏅 20 Başarı Rozeti & 5 Mini Oyun",
      f5_d: "Kusursuz %100, 10 Altın Kör Yazım, 50 Kombo Kırıcı gibi 20 rozet ve 5 arcade klavye oyunuyla sıkılmadan pratik yapın.",
      f6_t: "⭐ Bonus Sayı & Sembol Parkuru",
      f6_d: "Sayılar, Shift ve AltGr (₺, €, @) zorunlu mezuniyetten ayrılarak stressiz bonus parkur ve özel rozet olarak sunulur.",
      hof_title: "🏆 Onur Listesi (Hall of Fame)",
      hof_sub: "Kör yazım (gizli klavye) sertifika sınavında en yüksek hız ve doğruluğa ulaşan ustalar.",
      filter_all: "Tümü",
      btn_submit_hof: "🏅 Rekorunu Gönder",
      th_nick: "Kullanıcı",
      th_tier: "Seviye",
      th_cpm: "Hız (V/dk · WPM)",
      th_acc: "Doğruluk",
      th_badges: "Rozet",
      th_date: "Tarih",
      guide_title: "📚 Türkçe Q On Parmak Rehberi",
      guide_sub: "Zabıt Katipliği sınavı veya günlük hız için temel on parmak kuralları.",
      g1_t: "1. Temel Duruş (F ve J Çıkıntıları)",
      g1_d: "Sol işaret parmağınızı F, sağ işaret parmağınızı J tuşundaki kabartmaya yerleştirin. Diğer parmaklar A S D ve K L Ş üzerinde beklemelidir.",
      g2_t: "2. Önce Doğruluk, Sonra Hız",
      g2_d: "Araştırmalara göre %95 altındaki hız, Backspace gecikmesi nedeniyle gerçek hızı düşürür. Önce %97+ doğrulukla temiz ritim kurun; hız kendiliğinden artar.",
      g3_t: "3. Türkçe Özel Harfler (İ/I · Ğ/Ü · Ö/Ç · Ş)",
      g3_d: "Türkçe Q klavyede I üst sırada, İ orta sırada sağ serçe parmaktadır. Programdaki Karışan Çiftler dersiyle bu ayrımı hızla otomatikleştirin.",
      g4_t: "4. Günde 15 Dakika Kör Yazım",
      g4_d: "Haftada bir 2 saat yerine her gün 15 dakika klavyeye bakmadan (Gizli Mod) pratik yapmak, beyindeki motor hafızayı çok daha hızlı kalıcı hale getirir.",
      comm_title: "🐛 Hata Bildirimi & 💡 Öneri Panosu",
      comm_sub: "Bulduğunuz hataları veya eklenmesini istediğiniz özellikleri doğrudan geliştiriciye iletin. Tüm talepler GitHub Issues üzerinde şeffaf biçimde takip edilir.",
      bug_form_t: "🐛 Hata Bildir (Bug Report)",
      feat_form_t: "💡 Özellik Öner (Suggestion)",
      lbl_title: "Başlık",
      lbl_env: "İşletim Sistemi & Klavye",
      lbl_desc: "Hata Detayı / Tekrarlama Adımları",
      lbl_cat: "Kategori",
      lbl_idea: "Öneri Detayı",
      btn_send_bug: "GitHub'da Hata Bildir →",
      btn_send_feat: "GitHub'da Öneri Gönder →",
      live_board_t: "📋 Son Bildirimler & Öneriler",
      btn_all_issues: "Tümünü Gör →",
      sup_title: "☕ Geliştiriciye Destek Olun",
      sup_desc: "Keyboard Master TR tamamen ücretsiz ve reklamsız bir masaüstü projesidir. Beğendiyseniz bir kahve ısmarlayarak yeni diller ve özellikler eklememize destek olabilirsiniz.",
      btn_kreosus: "Kreosus ile Destek Ol (Yakında)",
      btn_sponsors: "GitHub Sponsors",
      btn_bmc: "Buy Me a Coffee",
      footer_note: "Türkçe Q On Parmak Eğitmeni · Açık ve Ücretsiz Dağıtım",
      smartscreen_t: "🛡️ Windows SmartScreen Güvenlik Notu:",
      smartscreen_d: "Ücretsiz bağımsız dağıtım olduğu için ilk açılışta mavi uyarı ekranı çıkabilir. Ek Bilgi → Yine de Çalıştır adımıyla güvenle açabilirsiniz.",
      read_more: "Detaylı Rehberi Oku →",
      btn_google_form: "📝 GitHub'sız Hızlı Form",
      faq_title: "❓ Sıkça Sorulan Sorular (SSS)",
      faq_q1: "Keyboard Master TR tamamen ücretsiz mi?",
      faq_a1: "Evet, %100 ücretsizdir. Hesap zorunluluğu olmadan çevrimdışı olarak tüm 13 aşamayı, 60 ASMR sesini ve 5 mini oyunu kullanabilirsiniz.",
      faq_q2: "Zabıt Katipliği 3 dakika sınavına uygun mu?",
      faq_a2: "Evet. 13. Aşamada 1, 3 ve 5 dakikalık kör yazım sertifika sınavları, Türkçe özel harf alıştırmaları ve zayıf tuş ≥%95 doğruluk kapısı bulunur.",
      faq_q3: "Windows SmartScreen mavi ekranı çıkarsa güvenli mi?",
      faq_a3: "Bağımsız ücretsiz dağıtım olduğu için ilk açılışta çıkabilir. Ek Bilgi → Yine de Çalıştır adımıyla güvenle başlatabilirsiniz.",
      changelog_title: "🚀 Sürüm Notları & Topluluk Katkıları",
      cl_1: "5 Seviye Kurs Sistemi (80 → 130 → 220 → 300 → 400 V/dk) & 🥈/🥇 Madalya Kilit Kapısı",
      cl_2: "60 Psikoakustik ASMR Ses (30 tuş + 30 hata) ve bağımsız ses önizleme",
      cl_3: "13 Aşamalı Kademeli Birleşik Müfredat & 20 Başarı Rozeti",
      cl_4: "10. Aşama Sayı & Semboller Bonus Parkura ayrıldı",
      asmr_title: "🎧 60 ASMR Sesten 4 Örneği Hemen Dinleyin",
      asmr_sub: "Uygulamanın kendi fiziksel ses motoruyla ürettiği rahatlatıcı tuş ve hata seslerini tıklayarak test edin:",
      asmr_clack: "Net ABS Clack",
      asmr_pebble: "Çakıl Taşı Tıkı",
      asmr_mahjong: "Mahjong Taşı (ASMR)",
      asmr_marimba: "Sıcak Marimba (Hata)",
      sci_title: "🧠 Bilimsel Tasarım Felsefesi & Araştırma Temeli",
      sci_sub: "Keyboard Master TR, sadece hız yarışı değil; kanıtlanmış motor öğrenme ve psikoakustik araştırmalarına dayanır.",
      sci1_t: "📚 Fitts & Posner (1967)",
      sci1_d: "Bilişsel (görerek öğrenme) → Çağrışımsal (görseli kapatma) → Otomatikleşme aşamaları, 🥈 Gümüş → 🥇 Altın madalya akışıyla doğrudan uygulanır.",
      sci2_t: "🔄 Logan & Crump Çift Döngü (2011)",
      sci2_d: "Usta yazım görsel haritayla değil, parmakların örtük motor hafızasıyla çalışır. Doğru anda klavyeyi gizlemek gerçek hızı açığa çıkarır.",
      sci3_t: "📊 136 Milyon Tuş Araştırması (CHI 2018)",
      sci3_d: "Aalto & Cambridge verilerine göre %95 altı doğrulukta Backspace gecikmesi hızı öldürür. Bu yüzden önce %96–98 doğruluk, sonra hız gelir.",
      who_title: "👥 Kimler İçin İdeal?",
      who1_t: "🏛️ Zabıt Katipliği & Sınav Adayları",
      who1_d: "3 dakikalık kör yazım sertifika sınavı, Türkçe özel harf çiftleri ve zayıf tuş ≥%95 kapısıyla sınav stresinde bile hatasız ritim.",
      who2_t: "🌱 İlk Kez Başlayanlar (Çocuk & Yetişkin)",
      who2_d: "80 V/dk dostça Başlangıç seviyesi ve adım adım sol/sağ el birleşik dersleriyle bunalmadan, keyifle on parmak öğrenin.",
      who3_t: "🌍 Türkçe Öğrenenler & Yabancılar",
      who3_d: "Hangi fiziksel klavyeyi kullanırsanız kullanın dahili Türkçe Q eşlemesi + kelime anlamları (EN/KO) ve 14 arayüz diliyle hemen başlayın.",
      cmp_title: "⚖️ Klasik Klavye Sitelerinden Farkı Nedir?",
      cmp_feat: "Özellik",
      cmp_other: "Genel Web Siteleri",
      cmp_r1: "Türkçe Q Kademeli Müfredat + Karışan Çiftler (İ/I, Ğ/Ü)",
      cmp_p1: "Kısıtlı / İngilizce odaklı",
      cmp_r2: "🥈 Görerek → 🥇 Otomatik Gizli Mod + Zayıf Tuş ≥%95",
      cmp_p2: "Yok / Manuel",
      cmp_r3: "60 Psikoakustik ASMR Tuş & Hata Sesi (Bağımsız Ses)",
      cmp_p3: "1–3 basit bip sesi",
      cmp_r4: "Çevrimdışı Kullanım, Reklamsız & Hesapsız",
      cmp_p4: "İnternet / Reklam / Üyelik",
      cmp_r5: "5 Arcade Mini Oyun & 20 Başarı Rozeti",
      cmp_p5: "Çoğunlukla yok",
      cr_title: "💌 Geliştiriciden Not",
      cr_p1: "Merhaba! Ben Güney Kore'den Türkiye'ye taşınmış ve burada yaşayan bir geliştiriciyim. Türkçe öğrenme yolculuğumda tam istediğim gibi bir Türkçe Q on parmak programı bulamayınca, 'ihtiyacım olanı kendim yapayım' diyerek Vibe Coding ile bu projeye başladım.",
      cr_p2: "Bu program hâlâ her gün bizzat kullanarak eksiklerini fark ettiğim ve özenle geliştirmeye devam ettiğim yaşayan bir proje. Tamamen ücretsiz olarak paylaşıyorum — hiçbir yük hissetmeden, gönül rahatlığıyla indirip kullanabilirsiniz.",
      cr_p3: "Kullanırken gördüğünüz hataları, eksik bulduğunuz yerleri veya 'şöyle olsa daha güzel olurdu' dediğiniz fikirleri yukarıdaki Hata & Öneri panosundan bana iletirseniz çok mutlu olurum. Türkçe öğrenme yolculuğumda bana kucak açan bu güzel ülkeye küçük bir hediye olsun. Her tuş vuruşunuz keyifle dolsun!",
      cr_sign: "— Türkiye'de yaşayan Koreli bir geliştiriciden sevgilerle 🇰🇷🤝🇹🇷",
    },
    ko: {
      nav_features: "주요 기능",
      nav_science: "설계 철학",
      nav_hof: "명예의 전당",
      nav_guide: "가이드",
      nav_community: "버그·제안",
      nav_creator: "제작자의 말",
      nav_support: "후원하기",
      nav_play: "웹 무료 체험",
      hero_tag: "✨ 웹 버전 무료 체험 · Desktop Pro 출시 예정 (Windows 10/11)",
      btn_play_web: "설치 없이 웹에서 무료 체험하기",
      btn_download: "Desktop Pro (출시 예정)",
      hero_meta: "웹 버전 100% 무료 체험 · Desktop Pro(60종 ASMR · 미니게임 5종 · 완전 오프라인) 정식 스토어 출시 준비 중!",
      pro_notice_t: "💎 Desktop Pro 정식 버전 준비 중:",
      pro_notice_d: "지금 무료 웹 버전으로 터키어 Q와 ASMR 사운드를 바로 체험해 보세요! 60종 ASMR 풀팩·5종 미니게임·영구 오프라인 저장을 담은 Windows Pro 버전은 곧 Microsoft Store / Steam으로 정식 출시됩니다.",
      hero_title: "터키어 Q 키보드, 보지 않고 빠르고 즐겁게 마스터하세요",
      hero_lead: "13단계 누적 커리큘럼, 60종 심리음향 ASMR 타건·오타음, 🥈보고/🥇숨김 메달 게이트, 20종 성취 뱃지로 터키어 터치 타이핑을 완벽하게 완성합니다.",
      btn_play_web: "설치 없이 웹에서 바로 연습하기",
      btn_preview_page: "🖼️ 고해상도 미리보기 (6장)",
      btn_all_previews: "🖼️ 6장 고해상도 전체 미리보기 (60종 사운드 · 미니게임 · 다크모드) →",
      btn_download: "Windows용 다운로드",
      btn_view_hof: "🏆 명예의 전당 보기",
      btn_report_bug: "🐛 버그 신고 / 제안",
      hero_meta: "무료 배포 · 로그인 없이 즉시 연습 · 14개 언어 지원 · 터키어 Q (ISO/ANSI) 완벽 대응",
      cap_home: "일일 목표 · 진행도 · 취약 키 자동 진단 대시보드",
      cap_curr: "13단계 누적 커리큘럼 & 실시간 출제 키 미리보기",
      cap_word: "시선 고정 실제 터키어 단어 연습 & 자동 숨김 전환",
      feat_title: "Keyboard Master TR만의 강점",
      feat_sub: "단순 속도 경쟁이 아니라, 인지심리학 기반 운동학습 설계로 진짜 블라인드 타자를 완성합니다.",
      f1_t: "🎯 5단계 등급 & 메달 게이트",
      f1_d: "입문(80타)·초급(130)·중급(220)·상급(300)·상위 1% 마스터(400타). 보고 🥈실버 → 숨김 🥇골드 메달을 모아 다음 단계를 여세요.",
      f2_t: "🎹 60종 심리음향 ASMR 사운드",
      f2_d: "ABS 클랙·조약돌·마작패·크리미 POM 등 타건음 30종 + 마림바·칼림바·첼레스타 등 듣기 편한 오타음 30종과 개별 볼륨 조절.",
      f3_t: "🛡️ 취약 키 ≥95% 통과 게이트",
      f3_d: "전체 평균이 높아도 단 하나의 취약 키(ğ, ü, ş, ı 등)가 95% 미만이면 통과를 보류해 빈틈없는 근육기억을 만듭니다.",
      f4_t: "🧩 왼손·오른손 대칭 누적 커리큘럼",
      f4_d: "중간줄(왼4→오른4→8) → 중앙 TYGHBN → 중간+윗줄 → 중간+아랫줄 → 터키어 혼동 쌍까지 완벽 대칭 누적 구조.",
      f5_t: "🏅 20종 성취 뱃지 & 미니게임 5종",
      f5_d: "퍼펙트 100%, 완전 블라인드, 50콤보 브레이커 등 20개 뱃지와 5종 아케이드 미니게임으로 지루할 틈이 없습니다.",
      f6_t: "⭐ 숫자·기호 보너스 트랙 분리",
      f6_d: "숫자·Shift·AltGr(₺, €, @)는 필수 졸업 요건에서 제외해 스트레스 없이 보너스 뱃지로 도전할 수 있습니다.",
      hof_title: "🏆 명예의 전당 (Hall of Fame)",
      hof_sub: "키보드 숨김 종합 검정에서 최고 기록을 세운 터키어 Q 마스터들의 기록입니다.",
      filter_all: "전체",
      btn_submit_hof: "🏅 내 기록 등록하기",
      th_nick: "닉네임",
      th_tier: "등급",
      th_cpm: "속도 (타수 · WPM)",
      th_acc: "정확도",
      th_badges: "뱃지",
      th_date: "날짜",
      guide_title: "📚 터키어 Q 터치 타이핑 가이드",
      guide_sub: "처음 시작하는 분과 현지 실무/시험 준비생을 위한 핵심 4원칙.",
      g1_t: "1. 홈포지션 기준점 (F와 J 돌기)",
      g1_d: "왼손 검지를 F, 오른손 검지를 J 돌기에 고정하고 나머지 손가락은 A S D / K L Ş 위에 가볍게 올려둡니다.",
      g2_t: "2. 속도보다 정확도가 먼저",
      g2_d: "정확도 95% 미만은 오타 수정 지연으로 실효 속도가 떨어집니다. 먼저 97% 이상 리듬을 잡으면 속도는 자연스럽게 올라갑니다.",
      g3_t: "3. 터키어 고유 문자 구분 (İ/I · Ğ/Ü · Ö/Ç · Ş)",
      g3_d: "점 없는 I는 윗줄, 점 있는 İ는 중간줄 오른손 새끼에 있습니다. 앱의 '혼동 쌍 집중' 단계로 빠르게 분리 익히기가 가능합니다.",
      g4_t: "4. 하루 15분 블라인드 루틴",
      g4_d: "주말에 몰아서 2시간 치기보다 매일 15분씩 숨김 모드로 연습할 때 손가락 운동 기억이 훨씬 빠르게 고착됩니다.",
      comm_title: "🐛 버그 신고 & 💡 기능 제안 게시판",
      comm_sub: "발견하신 버그나 추가되었으면 하는 기능을 남겨주세요. 모든 제보는 GitHub Issues 게시판에서 투명하게 관리됩니다.",
      bug_form_t: "🐛 버그 신고하기",
      feat_form_t: "💡 기능 제안하기",
      lbl_title: "제목",
      lbl_env: "OS 및 키보드 배열",
      lbl_desc: "버그 상세 내용 및 재현 방법",
      lbl_cat: "분류",
      lbl_idea: "제안 내용",
      btn_send_bug: "GitHub 게시판에 버그 등록 →",
      btn_send_feat: "GitHub 게시판에 제안 등록 →",
      live_board_t: "📋 최근 버그 신고 & 기능 제안",
      btn_all_issues: "전체 게시판 보기 →",
      sup_title: "☕ 개발자 후원하기",
      sup_desc: "Keyboard Master TR은 무료·무광고 데스크톱 프로그램입니다. 도움이 되셨다면 따뜻한 커피 한 잔으로 개발을 응원해 주세요.",
      btn_kreosus: "Kreosus로 후원하기 (준비 중)",
      btn_sponsors: "GitHub Sponsors",
      btn_bmc: "Buy Me a Coffee",
      footer_note: "터키어 Q 터치 타이핑 마스터 · 무료 배포 페이지",
      smartscreen_t: "🛡️ Windows SmartScreen 실행 안내:",
      smartscreen_d: "무료 개인 배포 앱이라 첫 실행 시 파란 경고창이 뜰 수 있습니다. '추가 정보 → 실행'을 눌러 안전하게 시작하세요.",
      read_more: "상세 가이드 읽기 →",
      btn_google_form: "📝 비회원 간편 제보 폼",
      faq_title: "❓ 자주 묻는 질문 (FAQ)",
      faq_q1: "Keyboard Master TR은 완전히 무료인가요?",
      faq_a1: "네, 100% 무료입니다. 회원가입 없이 오프라인으로 13단계 커리큘럼, 60종 ASMR 사운드, 5종 미니게임을 모두 이용할 수 있습니다.",
      faq_q2: "터키어 현지 타자 시험(3분 검정) 대비에도 적합한가요?",
      faq_a2: "네, 13단계 1·3·5분 숨김 모드 종합 검정과 터키어 혼동 문자 집중 훈련, 취약 키 ≥95% 통과 게이트가 포함되어 있습니다.",
      faq_q3: "Windows SmartScreen 경고가 뜨는데 안전한가요?",
      faq_a3: "유료 코드서명이 없는 무료 배포 프로그램에서 흔히 뜨는 안내입니다. '추가 정보 → 실행'으로 안심하고 실행하시면 됩니다.",
      changelog_title: "🚀 업데이트 노트 & 커뮤니티 기여",
      cl_1: "5단계 등급 코스(80 → 130 → 220 → 300 → 400타) & 🥈/🥇 메달 게이트 적용",
      cl_2: "60종 심리음향 ASMR 사운드(타건 30 + 오타 30) 및 개별 볼륨 미리듣기",
      cl_3: "13단계 대칭 누적 커리큘럼 & 20종 성취 뱃지 시스템",
      cl_4: "10단계 숫자·기호 보너스 트랙 분리 (필수 졸업 요건 제외)",
      asmr_title: "🎧 60종 ASMR 사운드 중 4종을 지금 바로 들어보세요",
      asmr_sub: "앱의 물리·모달 사운드 엔진이 직접 생성한 타건음과 오타음을 클릭해 미리 체험해 보세요:",
      asmr_clack: "경쾌한 ABS 클랙",
      asmr_pebble: "조약돌 클릭",
      asmr_mahjong: "마작패 딸깍 (ASMR)",
      asmr_marimba: "따뜻한 마림바 (오타음)",
      sci_title: "🧠 과학적 설계 철학 & 입증된 연구 근거",
      sci_sub: "단순한 타자 속도 테스트가 아니라, 검증된 운동학습·인지심리학 연구를 그대로 커리큘럼에 녹였습니다.",
      sci1_t: "📚 Fitts & Posner 3단계 모델 (1967)",
      sci1_d: "인지(보고 익히기) → 연합(시각 제거) → 자동화 과정을 🥈 실버(보고) → 🥇 골드(숨김) 메달 게이트로 구현했습니다.",
      sci2_t: "🔄 Logan & Crump 이중 루프 이론 (2011)",
      sci2_d: "숙련된 타이핑은 시각이 아닌 손가락의 암묵적 운동 루프로 작동합니다. 적절한 시점에 키보드를 숨겨야 진짜 자동화가 열립니다.",
      sci3_t: "📊 1억 3,600만 타건 연구 (CHI 2018)",
      sci3_d: "Aalto·케임브리지대 연구상 95% 미만 정확도는 백스페이스 지연으로 실효 속도가 급락합니다. 정확도 우선 후 속도가 따라옵니다.",
      who_title: "👥 이런 분들께 추천합니다",
      who1_t: "🏛️ 튀르키예 현지 타자 시험(Zabıt Katipliği) 준비생",
      who1_d: "3분 블라인드 종합 검정, 터키어 혼동 쌍 집중 훈련, 취약 키 ≥95% 게이트로 실전에서도 흔들리지 않는 리듬을 만듭니다.",
      who2_t: "🌱 처음 10손가락을 배우는 입문자 (아이·어르신)",
      who2_d: "부담 없는 80타 입문자 코스와 왼손·오른손 대칭 누적 단계로 좌절 없이 즐겁게 블라인드 타자에 입문합니다.",
      who3_t: "🌍 터키어를 배우는 외국인·교민 학습자",
      who3_d: "한국·영문 키보드에서도 내부 터키어 Q 자동 매핑, 영어/한국어 뜻 병기, 14개 언어로 즉시 연습할 수 있습니다.",
      cmp_title: "⚖️ 기존 타자 연습 사이트와 무엇이 다른가요?",
      cmp_feat: "비교 항목",
      cmp_other: "일반 웹 타자 사이트",
      cmp_r1: "터키어 Q 누적 커리큘럼 + 혼동 쌍 (İ/I, Ğ/Ü)",
      cmp_p1: "제한적 / 영문 중심",
      cmp_r2: "🥈 보고 → 🥇 자동 숨김 전환 + 취약 키 ≥95%",
      cmp_p2: "없음 / 수동 설정",
      cmp_r3: "60종 심리음향 ASMR 타건·오타음 (개별 볼륨)",
      cmp_p3: "1~3종 단순 비프음",
      cmp_r4: "100% 오프라인 · 무광고 · 회원가입 불필요",
      cmp_p4: "인터넷 · 광고 · 로그인",
      cmp_r5: "아케이드 미니게임 5종 & 성취 뱃지 20종",
      cmp_p5: "대부분 미지원",
      cr_title: "💌 제작자의 말",
      cr_p1: "안녕하세요! 저는 한국에서 이민 와 튀르키예에 거주하고 있는 제작자입니다. 터키어를 배우는 과정에서 제 손과 눈에 꼭 맞는 터키어 Q 타자 연습 프로그램을 찾지 못해, '필요한 걸 직접 만들어 쓰자'는 마음으로 바이브코딩을 통해 이 프로그램을 시작하게 되었습니다.",
      cr_p2: "지금도 매일 직접 사용하면서 불편한 점과 아쉬운 부분을 하나씩 다듬어 가고 있는 살아 있는 프로젝트입니다. 무료로 배포하는 프로그램이니 전혀 부담 갖지 마시고 편하게 사용해 주세요.",
      cr_p3: "사용하시면서 부족하거나 개선되었으면 하는 점, 버그나 오류를 발견하시면 위 게시판에 편하게 남겨주시면 감사하겠습니다. 터키어를 배우는 여정에 큰 힘이 되어준 이 나라에 작은 선물이 되었으면 합니다. 매 타건이 즐거운 시간이 되기를 바랍니다!",
      cr_sign: "— 튀르키예에 사는 한국인 제작자 드림 🇰🇷🤝🇹🇷",
    },
    en: {
      nav_features: "Features",
      nav_science: "Science",
      nav_hof: "Hall of Fame",
      nav_guide: "Guide",
      nav_community: "Bugs & Ideas",
      nav_creator: "Creator's Note",
      nav_support: "Support",
      nav_play: "Try Web Free",
      hero_tag: "✨ Free Web Edition · Desktop Pro Coming Soon (Windows 10/11)",
      btn_play_web: "Try Free in Browser (No Install)",
      btn_download: "Desktop Pro (Coming Soon)",
      hero_meta: "100% free Web Edition · Desktop Pro (60 ASMR sounds · 5 mini-games · offline) coming soon to Microsoft Store / Steam!",
      pro_notice_t: "💎 Desktop Pro Edition Coming Soon:",
      pro_notice_d: "Try the free Web Edition right in your browser! The full Windows Pro app with 60 ASMR sounds, 5 mini-games, and permanent offline storage is launching soon.",
      hero_title: "Master Turkish Q Touch Typing Without Looking",
      hero_lead: "13-stage cumulative curriculum, 60 psychoacoustic ASMR key & error sounds, Silver/Gold medal progression, and 20 achievement badges.",
      btn_play_web: "Practice Now in Browser (No Install)",
      btn_preview_page: "🖼️ Full Preview Gallery (6 Shots)",
      btn_all_previews: "🖼️ Explore All 6 High-Res Screenshots (60 Sounds · Games · Dark Mode) →",
      btn_download: "Download for Windows",
      btn_view_hof: "🏆 View Hall of Fame",
      btn_report_bug: "🐛 Report Bug / Suggest",
      hero_meta: "No account required · 14 UI languages · Full Turkish Q (ISO & ANSI) support",
      cap_home: "Daily Goal, Progress & Personal Diagnosis Dashboard",
      cap_curr: "13-Stage Cumulative Curriculum & Live Key Preview",
      cap_word: "Gaze-Fixed Real Turkish Word Practice & Auto-Blind Mode",
      feat_title: "Why Keyboard Master TR?",
      feat_sub: "Built on motor-learning science for permanent blind typing fluency.",
      f1_t: "🎯 5 Tiers & Silver/Gold Medal Gate",
      f1_d: "Starter (80 CPM) to Top-1% Master (400 CPM). Earn Silver 🥈 with visual guide, then Gold 🥇 in Hidden Mode to unlock the next stage.",
      f2_t: "🎹 60 Psychoacoustic ASMR Sounds",
      f2_d: "30 crisp physical keystroke sounds + 30 pleasant melodic error earcons with independent volume & live preview.",
      f3_t: "🛡️ Weak-Key ≥95% Gate",
      f3_d: "Even if overall accuracy is high, any single key below 95% (ğ, ü, ş, ı) is flagged before you advance.",
      f4_t: "🧩 Symmetric Cumulative Curriculum",
      f4_d: "Home (L4→R4→8) → Center TYGHBN → Home+Top → Home+Bottom → Turkish Confusable Pairs & Left/Right hand balance.",
      f5_t: "🏅 20 Badges & 5 Mini-Games",
      f5_d: "Unlock Perfect 100%, Blind Master, 50-Combo Breaker, and more while training with 5 arcade games.",
      f6_t: "⭐ Optional Bonus Symbols Track",
      f6_d: "Numbers, Shift & AltGr (₺, €, @) are separated from mandatory graduation as a stress-free bonus badge track.",
      hof_title: "🏆 Hall of Fame",
      hof_sub: "Top verified hidden-keyboard certification records across all 5 course tiers.",
      filter_all: "All",
      btn_submit_hof: "🏅 Submit Record",
      th_nick: "Player",
      th_tier: "Tier",
      th_cpm: "Speed (CPM · WPM)",
      th_acc: "Accuracy",
      th_badges: "Badges",
      th_date: "Date",
      guide_title: "📚 Turkish Q Touch-Typing Guide",
      guide_sub: "Essential principles for building fast, fatigue-free muscle memory.",
      g1_t: "1. Home Row Anchors (F & J)",
      g1_d: "Rest your index fingers on the F and J bumps; keep remaining fingers lightly on A S D and K L Ş.",
      g2_t: "2. Accuracy First, Speed Follows",
      g2_d: "Below 95% accuracy, error recovery latency kills net speed. Lock in 97%+ rhythm first.",
      g3_t: "3. Turkish Unique Pairs (İ/I · Ğ/Ü · Ö/Ç · Ş)",
      g3_d: "Dotless I sits on the top row while dotted İ sits on the right pinky home row. Drill confusable pairs to eliminate hesitation.",
      g4_t: "4. 15 Minutes Daily in Hidden Mode",
      g4_d: "Short daily blind-typing sessions consolidate motor memory far faster than occasional marathons.",
      comm_title: "🐛 Bug Reports & 💡 Feature Board",
      comm_sub: "Report bugs or propose new features directly. All community submissions are tracked transparently on GitHub Issues.",
      bug_form_t: "🐛 Report a Bug",
      feat_form_t: "💡 Suggest a Feature",
      lbl_title: "Title",
      lbl_env: "OS & Keyboard Layout",
      lbl_desc: "Details / Steps to Reproduce",
      lbl_cat: "Category",
      lbl_idea: "Feature Description",
      btn_send_bug: "Submit Bug on GitHub →",
      btn_send_feat: "Submit Idea on GitHub →",
      live_board_t: "📋 Recent Bug Reports & Suggestions",
      btn_all_issues: "View All on GitHub →",
      sup_title: "☕ Support the Developer",
      sup_desc: "Keyboard Master TR is free and ad-free. Buy a coffee to support new languages and updates.",
      btn_kreosus: "Support via Kreosus (Coming Soon)",
      btn_sponsors: "GitHub Sponsors",
      btn_bmc: "Buy Me a Coffee",
      footer_note: "Turkish Q Touch-Typing Trainer · Free Distribution",
      smartscreen_t: "🛡️ Windows SmartScreen Note:",
      smartscreen_d: "Because this is an indie free release, Windows may show a blue prompt on first launch. Click More Info → Run Anyway.",
      read_more: "Read Full Guide →",
      btn_google_form: "📝 Quick Form (No GitHub)",
      faq_title: "❓ Frequently Asked Questions",
      faq_q1: "Is Keyboard Master TR completely free?",
      faq_a1: "Yes, 100% free and offline. All 13 stages, 60 ASMR sounds, and 5 mini-games require no account.",
      faq_q2: "Does it include 3-minute blind certification exams?",
      faq_a2: "Yes. Stage 13 provides 1, 3, and 5-minute hidden-keyboard exams alongside Turkish special-letter drills and a ≥95% weak-key gate.",
      faq_q3: "Why does Windows SmartScreen appear on first launch?",
      faq_a3: "Unsigned indie freeware triggers SmartScreen initially. Click More Info → Run Anyway to launch safely.",
      changelog_title: "🚀 Release Notes & Community Credits",
      cl_1: "5-Tier Course System (80 → 130 → 220 → 300 → 400 CPM) & 🥈/🥇 Medal Gate",
      cl_2: "60 Psychoacoustic ASMR Sounds (30 key + 30 error) with independent live preview",
      cl_3: "13-Stage Cumulative Curriculum & 20 Achievement Badges",
      cl_4: "Stage 10 Numbers & Symbols separated as an optional Bonus Track",
      asmr_title: "🎧 Preview 4 of Our 60 ASMR Sounds Live",
      asmr_sub: "Click to hear the physical & modal audio engine built directly into Keyboard Master TR:",
      asmr_clack: "Crisp ABS Clack",
      asmr_pebble: "River Pebble Click",
      asmr_mahjong: "Mahjong Tile (ASMR)",
      asmr_marimba: "Warm Marimba (Error)",
      sci_title: "🧠 Scientific Design Philosophy & Research",
      sci_sub: "Grounded in peer-reviewed motor-learning and psychoacoustic research.",
      sci1_t: "📚 Fitts & Posner (1967)",
      sci1_d: "Cognitive (visual) → Associative (blind) → Autonomous stages are built directly into the 🥈 Silver → 🥇 Gold medal flow.",
      sci2_t: "🔄 Logan & Crump Two-Loop (2011)",
      sci2_d: "Skilled typing runs on implicit finger motor loops, not conscious visual lookup. Hiding the keyboard at the right moment unlocks true fluency.",
      sci3_t: "📊 136M Keystroke Study (CHI 2018)",
      sci3_d: "Aalto & Cambridge telemetry proves errors below 95% destroy net speed via Backspace latency. Accuracy comes first; speed follows naturally.",
      who_title: "👥 Who Is It Built For?",
      who1_t: "🏛️ Turkish Exam Candidates (Zabıt Katipliği)",
      who1_d: "3-minute blind certification exams, Turkish confusable pairs, and ≥95% weak-key gating for rock-solid exam rhythm.",
      who2_t: "🌱 True Beginners (Kids & Adults)",
      who2_d: "Gentle 80 CPM Starter tier and symmetric Left/Right hand cumulative steps prevent early frustration.",
      who3_t: "🌍 Expats & Turkish Learners",
      who3_d: "Internal Turkish Q mapping works on any physical keyboard, paired with EN/KO word meanings and 14 UI languages.",
      cmp_title: "⚖️ How Does It Compare to Standard Typing Sites?",
      cmp_feat: "Feature",
      cmp_other: "Generic Web Sites",
      cmp_r1: "Turkish Q Cumulative Curriculum + Confusable Pairs",
      cmp_p1: "Limited / English-centric",
      cmp_r2: "🥈 Visual → 🥇 Auto-Hidden Mode + Weak-Key ≥95%",
      cmp_p2: "None / Manual",
      cmp_r3: "60 Psychoacoustic ASMR Key & Error Sounds",
      cmp_p3: "1–3 basic beeps",
      cmp_r4: "100% Offline, Ad-Free & No Account Needed",
      cmp_p4: "Online / Ads / Sign-up",
      cmp_r5: "5 Arcade Mini-Games & 20 Achievement Badges",
      cmp_p5: "Rarely included",
      cr_title: "💌 A Note from the Creator",
      cr_p1: "Hello! I am a Korean creator who immigrated to and lives in Turkey. While learning Turkish, I couldn't find a Turkish Q typing trainer that fit my needs—so I started building what I needed myself through Vibe Coding.",
      cr_p2: "This is a living project that I still use every single day and continue polishing piece by piece. It is shared 100% free—please enjoy it without any burden.",
      cr_p3: "If you spot any bugs, rough edges, or ideas that could make it even better, please share them on the board above. May this be a small gift to the country that welcomed me on my Turkish learning journey—wishing you joy in every keystroke!",
      cr_sign: "— With gratitude from a Korean developer living in Turkey 🇰🇷🤝🇹🇷",
    },
  };

  const TIER_LABELS = {
    master: "👑 Master",
    advanced: "🔥 İleri / Advanced",
    intermediate: "🌿 Orta / Interm.",
    beginner: "🍀 Temel / Beginner",
    starter: "🌱 Başlangıç / Starter",
  };

  const detectBrowserLang = () => {
    const nav = (navigator.language || "tr").toLowerCase();
    if (nav.startsWith("ko")) return "ko";
    if (nav.startsWith("en")) return "en";
    return "tr";
  };
  let curLang = localStorage.getItem("km_lang") || detectBrowserLang();
  if (!I18N[curLang]) curLang = "tr";
  let curTierFilter = "all";
  let hofRows = [];

  function applyLang(lang) {
    curLang = lang;
    localStorage.setItem("km_lang", lang);
    document.documentElement.lang = lang;
    const dict = I18N[lang] || I18N.tr;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (dict[k]) el.textContent = dict[k];
    });
    document.getElementById("lang-select").value = lang;
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("km_theme", theme);
    document.getElementById("theme-toggle").textContent = theme === "dark" ? "☀️" : "🌙";
  }

  function renderHoF() {
    const tbody = document.getElementById("hof-tbody");
    const filtered = curTierFilter === "all" ? hofRows : hofRows.filter((r) => r.tier === curTierFilter);
    tbody.innerHTML = filtered
      .map((r, idx) => {
        const medal = idx === 0 ? "🥇" : idx === 1 ? "🥈" : idx === 2 ? "🥉" : `${idx + 1}`;
        return `
          <tr>
            <td><strong>${medal}</strong></td>
            <td><strong>${escapeHtml(r.nickname)}</strong></td>
            <td><span class="tier-pill">${TIER_LABELS[r.tier] || r.tier}</span></td>
            <td><strong>${r.cpm}</strong> <span style="color:var(--text-muted)">(${r.wpm} WPM)</span></td>
            <td>${r.accuracy.toFixed(1)}%</td>
            <td>🏅 ${r.badges}</td>
            <td style="color:var(--text-muted)">${escapeHtml(r.date)}</td>
          </tr>`;
      })
      .join("");
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function initLinks() {
    document.getElementById("ver-badge").textContent = cfg.APP_VERSION || "v2.5.0";
    const btnDl = document.getElementById("btn-download");
    if (cfg.STORE_URL) {
      btnDl.href = cfg.STORE_URL;
      btnDl.setAttribute("target", "_blank");
      btnDl.classList.remove("btn-disabled");
    } else {
      btnDl.href = "#pro-notice";
      btnDl.removeAttribute("target");
      btnDl.classList.add("btn-disabled");
    }
    document.getElementById("btn-all-issues").href = `${repoUrl}/issues`;
    document.getElementById("btn-submit-hof").href =
      `${repoUrl}/issues/new?template=hall_of_fame.yml&labels=hall-of-fame&title=${encodeURIComponent("[Hall of Fame] My Record")}`;

    const setSupportBtn = (id, url) => {
      const el = document.getElementById(id);
      if (url) {
        el.href = url;
        el.classList.remove("btn-disabled");
      } else {
        el.href = "#support";
        el.removeAttribute("target");
        el.classList.add("btn-disabled");
      }
    };
    setSupportBtn("btn-kreosus", cfg.KREOSUS_URL);
    setSupportBtn("btn-sponsors", cfg.GITHUB_SPONSORS_URL);
    setSupportBtn("btn-bmc", cfg.BUYMEACOFFEE_URL);

    if (cfg.GOOGLE_FORM_URL) {
      const gf = document.getElementById("btn-google-form");
      gf.href = cfg.GOOGLE_FORM_URL;
      gf.style.display = "inline-flex";
    }
  }

  function initAnalytics() {
    if (cfg.GA4_MEASUREMENT_ID) {
      const s = document.createElement("script");
      s.async = true;
      s.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(cfg.GA4_MEASUREMENT_ID)}`;
      document.head.appendChild(s);
      window.dataLayer = window.dataLayer || [];
      window.gtag = function () { window.dataLayer.push(arguments); };
      window.gtag("js", new Date());
      window.gtag("config", cfg.GA4_MEASUREMENT_ID);
    }
    if (cfg.GOATCOUNTER_CODE) {
      const gc = document.createElement("script");
      gc.async = true;
      gc.setAttribute("data-goatcounter", `https://${cfg.GOATCOUNTER_CODE}.goatcounter.com/count`);
      gc.src = "//gc.zgo.at/count.js";
      document.head.appendChild(gc);
    }
  }

  function loadLiveGitHubStats() {
    if (!isConfigured) return;
    fetch(`https://api.github.com/repos/${repoPath}`)
      .then((r) => r.json())
      .then((repo) => {
        if (repo && typeof repo.stargazers_count === "number") {
          document.getElementById("stat-stars").textContent = String(repo.stargazers_count);
          document.getElementById("stat-issues").textContent = String(repo.open_issues_count || 0);
        }
      })
      .catch(() => {});

    fetch(`https://api.github.com/repos/${repoPath}/releases`)
      .then((r) => r.json())
      .then((releases) => {
        if (!Array.isArray(releases) || releases.length === 0) return;
        let totalDownloads = 0;
        releases.forEach((rel) => {
          (rel.assets || []).forEach((a) => { totalDownloads += Number(a.download_count || 0); });
        });
        document.getElementById("stat-dl-count").textContent = totalDownloads.toLocaleString();
        const latest = releases[0];
        const zipAsset = (latest.assets || []).find((a) => /\.zip$|\.exe$/i.test(a.name || ""));
        if (zipAsset && zipAsset.browser_download_url) {
          const mb = (Number(zipAsset.size || 0) / (1024 * 1024)).toFixed(1);
          document.getElementById("ver-badge").textContent = latest.tag_name || cfg.APP_VERSION;
          document.getElementById("stat-pkg-info").textContent = `${latest.tag_name} (${mb} MB)`;
          if (!cfg.DOWNLOAD_URL) {
            document.getElementById("btn-download").href = zipAsset.browser_download_url;
            const navDl = document.getElementById("nav-download");
            if (navDl) navDl.href = zipAsset.browser_download_url;
          }
        }
      })
      .catch(() => {});
  }

  async function loadLeaderboard() {
    if (window.KMCloud && window.KMCloud.isConfigured()) {
      try {
        const live = await window.KMCloud.fetchHallOfFame(50);
        if (Array.isArray(live) && live.length > 0) {
          hofRows = live;
          renderHoF();
          return;
        }
      } catch (_) {}
    }
    fetch("data/leaderboard.json")
      .then((r) => r.json())
      .then((rows) => {
        hofRows = Array.isArray(rows) ? rows : [];
        renderHoF();
      })
      .catch(() => {
        hofRows = [];
        renderHoF();
      });
  }

  function loadIssueFeed() {
    const feed = document.getElementById("issue-feed");
    const renderItems = (items) => {
      feed.innerHTML = items
        .map((it) => {
          const isBug = (it.labels || []).some((l) => String(l.name || l).toLowerCase().includes("bug"));
          return `
            <li>
              <a class="issue-item" href="${it.html_url || "#"}" target="_blank" rel="noopener">
                <span>${escapeHtml(it.title)}</span>
                <span class="issue-badge ${isBug ? "bug" : "feat"}">${isBug ? "🐛 Bug" : "💡 Suggestion"}</span>
              </a>
            </li>`;
        })
        .join("");
    };

    if (!isConfigured) {
      renderItems([
        { title: "[Öneri] Zabıt Katipliği 3 dakikalık resmi sınav metin paketi", labels: ["enhancement"], html_url: `${repoUrl}/issues` },
        { title: "[Öneri] Yeni ASMR mekanik ses: Kristal su damlası", labels: ["enhancement"], html_url: `${repoUrl}/issues` },
        { title: "[Bug] Sağ Shift tuşu bazı ISO klavyelerde geç algılanıyor (Çözüldü)", labels: ["bug"], html_url: `${repoUrl}/issues` },
      ]);
      return;
    }

    fetch(`https://api.github.com/repos/${repoPath}/issues?state=open&per_page=6`)
      .then((r) => r.json())
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) {
          renderItems(data.filter((d) => !d.pull_request));
        } else {
          feed.innerHTML = `<li style="color:var(--text-muted); padding:8px;">Henüz açık bildirim yok. İlk öneriyi siz gönderin!</li>`;
        }
      })
      .catch(() => {
        feed.innerHTML = `<li style="color:var(--text-muted); padding:8px;">GitHub Issues bağlantısı bekleniyor.</li>`;
      });
  }

  // Wire events
  document.getElementById("lang-select").addEventListener("change", (e) => applyLang(e.target.value));
  document.getElementById("theme-toggle").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(cur === "dark" ? "light" : "dark");
  });
  document.querySelectorAll("#tier-filters .chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#tier-filters .chip").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      curTierFilter = btn.getAttribute("data-tier") || "all";
      renderHoF();
    });
  });

  document.getElementById("bug-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const title = `[Bug] ${document.getElementById("bug-title").value.trim()}`;
    const env = document.getElementById("bug-env").value.trim();
    const desc = document.getElementById("bug-desc").value.trim();
    const body = `### Environment / Ortam\n${env || "-"}\n\n### Details / Detaylar\n${desc}\n\n*Submitted from Keyboard Master Web*`;
    const url = `${repoUrl}/issues/new?labels=bug&title=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
    window.open(url, "_blank", "noopener");
  });

  document.getElementById("feat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const cat = document.getElementById("feat-cat").value;
    const title = `[Suggestion][${cat}] ${document.getElementById("feat-title").value.trim()}`;
    const desc = document.getElementById("feat-desc").value.trim();
    const body = `### Category / Kategori\n${cat}\n\n### Suggestion / Öneri\n${desc}\n\n*Submitted from Keyboard Master Web*`;
    const url = `${repoUrl}/issues/new?labels=enhancement&title=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
    window.open(url, "_blank", "noopener");
  });

  document.querySelectorAll(".asmr-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const src = btn.getAttribute("data-sound");
      if (!src) return;
      const audio = new Audio(src);
      audio.volume = 0.85;
      btn.classList.add("playing");
      audio.play().catch(() => {});
      setTimeout(() => btn.classList.remove("playing"), 220);
    });
  });

  // Landing page click-to-zoom lightbox
  const hlb = document.getElementById("home-lightbox");
  if (hlb) {
    const hlbImg = document.getElementById("hlb-img");
    const hlbCap = document.getElementById("hlb-cap");
    document.querySelectorAll(".shot-card[data-zoom]").forEach((card) => {
      card.addEventListener("click", () => {
        hlbImg.src = card.getAttribute("data-zoom");
        hlbCap.textContent = card.querySelector(".cap")?.textContent || "";
        hlb.hidden = false;
      });
    });
    const closeHlb = () => { hlb.hidden = true; };
    document.getElementById("hlb-close").addEventListener("click", closeHlb);
    hlb.addEventListener("click", (e) => { if (e.target === hlb) closeHlb(); });
    document.addEventListener("keydown", (e) => { if (!hlb.hidden && e.key === "Escape") closeHlb(); });
  }

  async function initCloudFeatures() {
    if (!window.KMCloud || !window.KMCloud.isConfigured()) return;
    window.KMCloud.trackVisit("home");

    // Remote Site Settings + Live Top Banner + Announcements
    try {
      const [settings, notices] = await Promise.all([
        window.KMCloud.fetchSiteSettings().catch(() => null),
        window.KMCloud.fetchAnnouncements(6).catch(() => []),
      ]);
      const bannerEl = document.getElementById("live-banner");
      const pinned = (notices || []).find((n) => n.pinned);
      const bannerTxt = (settings && settings.customBanner) || (pinned ? `📢 ${pinned.title}${pinned.body ? " — " + pinned.body : ""}` : "");
      if (bannerEl && bannerTxt) {
        bannerEl.textContent = bannerTxt;
        bannerEl.hidden = false;
      }
      if (settings && settings.storeUrl) {
        const dl = document.getElementById("btn-download");
        if (dl) { dl.href = settings.storeUrl; dl.classList.remove("btn-disabled"); dl.setAttribute("target", "_blank"); }
      }
      if (settings && settings.kreosusUrl) {
        const kr = document.getElementById("btn-kreosus");
        if (kr) { kr.href = settings.kreosusUrl; kr.classList.remove("btn-disabled"); kr.setAttribute("target", "_blank"); }
      }
      const listEl = document.getElementById("live-notices-list");
      if (listEl) {
        if (notices && notices.length) {
          listEl.innerHTML = notices.map((n) => `
            <div style="padding:8px 10px; border-radius:8px; background:var(--surface-alt); border:1px solid var(--border);">
              <div style="display:flex; justify-content:space-between; gap:8px; font-weight:700; font-size:0.9rem;">
                <span>${n.pinned ? "📌 " : "📢 "}${escapeHtml(n.title)}</span>
                <span style="color:var(--text-muted); font-size:0.78rem;">${escapeHtml(n.date || "")}</span>
              </div>
              ${n.body ? `<div style="color:var(--text-muted); font-size:0.84rem; margin-top:3px;">${escapeHtml(n.body)}</div>` : ""}
            </div>
          `).join("");
        } else {
          listEl.innerHTML = `<div style="color:var(--text-muted); font-size:0.86rem;">Henüz yeni duyuru yok.</div>`;
        }
      }
    } catch (_) {}

    // Non-GitHub Quick Feedback Form
    const qfb = document.getElementById("quick-fb-form");
    if (qfb) {
      qfb.addEventListener("submit", async (e) => {
        e.preventDefault();
        const st = document.getElementById("qfb-status");
        st.textContent = "Gönderiliyor...";
        try {
          await window.KMCloud.submitFeedback({
            type: document.getElementById("qfb-type").value,
            title: document.getElementById("qfb-title").value,
            contact: document.getElementById("qfb-contact").value,
            message: document.getElementById("qfb-msg").value,
            source: "web_home",
          });
          qfb.reset();
          st.style.color = "#16a34a";
          st.textContent = "✅ Teşekkürler! Mesajınız doğrudan geliştiriciye ulaştı.";
        } catch (err) {
          st.style.color = "#ef4444";
          st.textContent = "❌ Gönderilemedi: " + (err.message || err);
        }
      });
    }

    // Desktop Pro Waitlist Form
    const wlf = document.getElementById("waitlist-form");
    if (wlf) {
      wlf.addEventListener("submit", async (e) => {
        e.preventDefault();
        const msg = document.getElementById("wl-msg");
        msg.textContent = "Kaydediliyor...";
        try {
          await window.KMCloud.joinWaitlist(
            document.getElementById("wl-email").value,
            document.getElementById("wl-note").value
          );
          wlf.reset();
          msg.style.color = "#16a34a";
          msg.textContent = "✅ Kayıt alındı! Desktop Pro çıktığında size haber vereceğiz.";
        } catch (err) {
          msg.style.color = "#ef4444";
          msg.textContent = "❌ Hata: " + (err.message || err);
        }
      });
    }
  }

  // Init
  applyTheme(localStorage.getItem("km_theme") || "light");
  applyLang(curLang);
  initLinks();
  initAnalytics();
  loadLeaderboard();
  loadIssueFeed();
  initCloudFeatures();
})();
