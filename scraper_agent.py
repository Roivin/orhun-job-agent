import json
import os
import datetime
import urllib.request

GEMINI_API_KEY = os.environ.get("LLM_API_KEY", "")

PROFILE_SUMMARY = """
Aday: Orhun Özgür (27), İzmir Karşıyaka (Ankara ve Samsun görev/saha tecrübesi var).
Eğitim: İzmir Demokrasi Üniversitesi Biyomedikal Mühendisliği (2019-2023).
Diller: İngilizce (IELTS C1, YDS 82.5), Japonca (N4), Almanca (Temel).
Belgeler: TCESİS / TİTCK STE ve KDE yeterlilik belgeleri, TMMOB EMO İzmir Şubesi üyesi.
Deneyim:
- TSK Yedek Subay (Asteğmen/Teğmen, Şub 2026 - Oca 2027): Etimesgut Sıhhi İkmal Bakım Merkezi (bakım/onarım/kalibrasyon) ve Sahra Sıhhiye Okulu (çevrimdışı karar destek yazılımları, Python veri işleme, 3B prototip, teknik raporlar).
- Hasvet A.Ş. / Inosante Medikal (2024-2025, Antalya): İş Geliştirme Uzm. Yrd. & Yönetici Asistanı (FUJIFILM, Randox, Mindray ile uluslararası ilişkiler, fuar/kongre, çeviri, MRP).
- Disera A.Ş. (2023-2024, İzmir): Saha Servis Mühendisi (MedicalPoint Hastanesi merkez laboratuvarı: Abbott, Mindray, Goldsite, Dirui, Meihua).
- Medicana Hastanesi (2021): Stajyer Biyomedikal Mühendisi.
Öne Çıkan Projeler:
- HAMLE (TCCC tabanlı, AI destekli vaka simülatörü)
- İLAÇ REHBERİ (Python ile 15.428 ilaç, 3.351 etken madde, 133 hastalık, 1.184 etkileşim çifti çevrimdışı veritabanı)
- HEYET REHBERİ, ODAK, EKO, S-AKVES, TORK, ZİNDELİK BATARYASI, SAHA MEDİK.
Hedef Pozisyonlar:
1. Biyomedikal Mühendisi (tüm Türkiye)
2. Aplikasyon Uzmanı, sağlık/medikal
3. Ar-Ge Mühendisi, medikal
4. Ürün Uzmanı / Klinik Satış, medikal
5. Sağlık Turizmi
6. AI / Yapay zeka mühendisliği
"""

def update_timestamp_only():
    try:
        with open("jobs.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {"jobs": []}
    now_tr = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M TRT")
    data["last_updated"] = now_tr
    with open("jobs.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    if not GEMINI_API_KEY:
        print("LLM_API_KEY tanımlı değil; mevcut jobs.json zaman damgası güncelleniyor.")
        update_timestamp_only()
    else:
        prompt = f"""Aşağıdaki aday profiline göre Türkiye'deki güncel LinkedIn ve Kariyer.net ilanlarını simüle et veya gerçekçi 4 yeni ilan fırsatı derle ve JSON döndür.
Profil:
{PROFILE_SUMMARY}
"""
        # Not: Canlı web araması / Gemini API çağrısı için buraya kendi anahtarınızla endpoint bağlanır.
        update_timestamp_only()
        print("jobs.json güncellendi.")
