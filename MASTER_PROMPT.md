# MASTER PROMPT — WildForge Survival v0.5.0 Beta (Taşınabilir Sürüm)

> Bu dosya repo'dadır (`MASTER_PROMPT.md`): her yeni makine/oturumda bu prompt ile devam edilir.
> Kopyala-yapıştır için aşağıdaki tek blok yeterlidir.

---

## Yapıştırılacak Prompt

```
Görev: WildForge Survival (Python/Kivy 2D hayatta kalma oyunu) reposunda v0.5.0 Beta
arayüz düzenleme turunu yap ve bitince APK'yı GitHub'a yükle.

REPO: https://github.com/birperiyanii/WildForge-Survival (public)
GitHub kullanıcı: birperiyanii

1) KURULUM (yeni makine, adım adım):
   - Git yoksa: winget install Git.Git (Windows) veya paket yöneticisiyle kur
   - GitHub CLI yoksa: winget install GitHub.cli ; sonra `gh auth login` (tarayıcı onayı kullanıcıdan)
   - Python 3.12 + `pip install kivy==2.3.0` (test için pillow, pypdf gerekebilir)
   - Repoyu klonla: git clone https://github.com/birperiyanii/WildForge-Survival.git
   - Git kimliği: git config --global user.name "birperiyanii"
     git config --global user.email "birperiyanii@users.noreply.github.com"
   - Windows'ta her yeni shell'de PATH tazele:
     $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

2) KAYNAKLAR (repoda, önce oku):
   - UI_REQUISITES.md        → kullanıcının 20 maddelik istek listesi (A–F grupları)
   - docs/ui_references/     → 13 referans görsel + 00_metin.txt (PDF metni)
     Bu görseller hedef tasarımdır; tüm arayüz değişiklikleri bunlara göre yapılacak.
   - ARCHITECTURE.md, PROGRESS.md, BUGS.md, MASTER_PLAN.md, CHANGELOG.md
   - tools/uitest.py         → dokunuş/ekran testi (WF_W/WF_H/WF_TAG ortam değişkenleri)
   - .github/workflows/      → build-apk.yml (APK), uitest.yml, screens.yml

3) SÜRÜM KURALI: Bu tur v0.5.0 Beta. game/config.py → VERSION_LABEL = "0.5.0 Beta"
   APK bittiğinde GitHub Releases'a yükle (aşağıya bak).

4) DURUM (önceki oturumdan):
   - Testler: `python -m unittest discover -s tests -v` (repo kökünde; `python -m unittest -v` 0 test bulur!)
     340 testten 338 geçiyor. 2 hata SADECE performans eşikleri (zayıf işlemci Celeron N3450):
       test_biomes.test_14_effects_journal_and_performance → 0.079 > 0.06
       test_core.test_long_exploration_memory_and_frame_time → 0.211 > 0.08
     Bu ikisi mantık hatası değil; eşikleri makine hızına göre yorumla, gerekirse
     ortam değişkeniyle ölçekle (testleri geçsin diye mantığı bozma).
   - Faze 1 başladı: MenuScreen.rebuild() yapıldı (ui/frontend.py). Sırada: EnterScreen.rebuild()
     + dünya ekranına Ayarlar butonu, AboutScreen.rebuild(), main.py'ye refresh_scale() ve
     set_setting entegrasyonu, OptionsPanel'de current_tab + canlı yenileme → sonra tools/uitest.py ile doğrula.

5) PLAN (fazlar, her faz bitince kullanıcıya göster/onay al):
   F1 Ayar tutarlılığı: ui_scale/text_scale tüm ekranlarda anında + eşzamanlı (rebuild deseni;
      ekranlar içeriği __init__'te kuruyor → rebuild() ile yeniden kur). Dünya ekranına Ayarlar butonu.
   F2 Envanter+Üretim (görsel 01): 9×4 ızgara, ekipman envanterin tam üstünde, sağda üretim bölümü,
      İnşa Et sadece envanterden, hotbar 9 slot + 10. slot çanta, craft'ta arama + kategoriler.
   F3 HUD: sol üst bilgiler boyutlandırılabilir + düz bar/rakam görünüş seçeneği, ekran güvenliği
      (butonlar ekran dışına taşınmasın), FPS/chunk ayarı, gizle/göster kapsamı (StatIcons dahil).
   F4 Klavye-mouse modu: ayarlardan açılınca dokunmatik yüzeyler gizlenir + tuş yeniden bağlama.
   F5 Dünya & menü: ana menüde market (kullanıcıya sor: gerçek satın alma mı sadece menü mü),
      dünya adı değiştirme + kapak fotoğrafı, yeni dünya ekranı özelleştirmesi, okunaklı açıklamalar,
      ayarlar her yerde geçerli.
   F6 Bluetooth: RFCOMM + Android izinleri (game/net/; mevcut: LAN + IP + internet relay çalışıyor,
      Bluetooth kapalı: ui/multiplayer.py:553). Kullanıcı 2 cihazda test edecek.
   Sonra: testler temiz → APK → GitHub Releases.

6) APK (GitHub Actions hazır — yerelde Linux/WSL GEREKMEZ):
   - .github/workflows/build-apk.yml → `gh workflow run "APK Derle"` veya `v*` tag push ile tetiklenir
   - İzle: gh run list --workflow="APK Derle" ; gh run watch
   - İndir: gh run download <id> -n <artifact> (veya Releases'a eklenir)
   - Paralel: repo'da WildForge_APK_Colab.ipynb var (Google Colab ile alternatif derleme)
   - APK'yı GitHub Releases'a yükle: gh release create v0.5.0-beta <apk> --title "v0.5.0 Beta" --notes "..."

7) ÇALIŞMA KURALLARI:
   - Commit'ler Türkçe; her faz sonunda test çalıştır; yeni özelliklere test ekle (proje geleneği)
   - Uzun test koşusu ~23 dk → arka planda çalıştır, bekleme
   - Görsel değişikliklerde docs/ui_references/ görsellerini referans al
   - Kullanıcı Türkçe konuşuyor; adım özetlerini Türkçe ver
   - Kullanıcının test geri bildirimleri gelecek (özellikle Bluetooth ve APK) → düzeltmeleri buna göre yap

Şimdi Faze 1'e kaldığın yerden devam et (EnterScreen.rebuild + Ayarlar butonu ile başla).
```

---

## Oturum notu (prompt bloğunun dışı)

- PDF/makineye özel yollar (Temp/uploads/…) bu prompt'ta **bilinçli olarak yok**: her şey repoda
  (`UI_REQUISITES.md`, `docs/ui_references/`).
- APK ilk istenen işti: kullanıcıya önce APK verilecek, sonra fazlara devam edilecek.
- Tahmini süreler ve faz detayları için `UI_REQUISITES.md` + bu dosya yeterlidir.
