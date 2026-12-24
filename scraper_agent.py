import json
import os
import datetime
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import re

GEMINI_API_KEY = os.environ.get("LLM_API_KEY", "").strip()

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

SEARCH_QUERIES = [
    'site:linkedin.com/jobs ("Biyomedikal Mühendisi" OR "Biomedical Engineer") Türkiye',
    'site:linkedin.com/jobs ("Aplikasyon Uzmanı" OR "Application Specialist") medikal OR sağlık',
    'site:linkedin.com/jobs ("Ar-Ge" OR "Yapay Zeka" OR "AI") (medikal OR sağlık) Türkiye',
    'site:kariyer.net ("Biyomedikal" OR "Aplikasyon Uzmanı" OR "Klinik Destek")',
    'site:kariyer.net ("Sağlık Turizmi" OR "Ürün Uzmanı") medikal'
]

def fetch_rss_jobs(max_items=12):
    found = []
    seen_links = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    for query in SEARCH_QUERIES:
        encoded = urllib.parse.quote(query)
        rss_url = f"https://news.google.com/rss/search?q={encoded}&hl=tr&gl=TR&ceid=TR:tr"
        try:
            req = urllib.request.Request(rss_url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date = (item.findtext("pubDate") or "").strip()
                if not link or link in seen_links:
                    continue
                seen_links.add(link)
                source = "LinkedIn" if "linkedin" in query.lower() else "Kariyer.net"
                found.append({
                    "raw_title": title,
                    "url": link,
                    "source": source,
                    "pub_date": pub_date
                })
                if len(found) >= max_items:
                    return found
        except Exception as e:
            print(f"RSS uyarı ({query}): {e}")
    return found

def call_gemini(raw_jobs):
    today_tr = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).strftime("%Y-%m-%d")
    prompt = f"""Sen kıdemli bir kariyer ve iş ilanı analiz ajanısın.
Aşağıdaki aday profilini ve RSS üzerinden toplanan ham ilan başlıklarını incele.
Sadece aday profiline uygun olanları seç (en fazla 8 adet) ve her biri için geçerli bir JSON dizisi döndür.

Kurallar:
- Yanıtında markdown veya ```json etiketi kullanma; sadece saf JSON nesnesi döndür.
- Her ilan için şu anahtarları eksiksiz doldur:
  id, title, company, source ("LinkedIn" veya "Kariyer.net"), location, work_model ("Ofis", "Hibrit" veya "Uzaktan"),
  category, posted_date ("{today_tr}"), match_score (70-98 arası tam sayı), url,
  summary (3 kısa maddelik dizi),
  company_intel (nesne: reputation, owners, hq, salary_estimate),
  portfolio (metin),
  red_flags (varsa kısa uyarı, yoksa boş string ""),
  cover_letter (adayın deneyimleri ve HAMLE, İLAÇ REHBERİ, HEYET REHBERİ, S-AKVES gibi en alakalı projelerini anan 1 paragraflık Türkçe önyazı).

ADAY PROFİLİ:
{PROFILE_SUMMARY}

HAM İLANLAR:
{json.dumps(raw_jobs, ensure_ascii=False)}

Döndürülecek üst JSON formatı:
{{ "jobs": [ ... ] }}
"""

    endpoint = f"[https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=](https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=){GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = re.sub(r"^```json\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    parsed = json.loads(text)
    return parsed.get("jobs", [])

def load_existing():
    try:
        with open("jobs.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"last_updated": "", "jobs": []}

def save_jobs(jobs_list):
    now_tr = (datetime.datetime.utcnow() + datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M TRT")
    out = {
        "last_updated": now_tr,
        "jobs": jobs_list
    }
    with open("jobs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    existing = load_existing()

    if not GEMINI_API_KEY:
        print("LLM_API_KEY tanımlı değil; mevcut jobs.json korunuyor.")
        save_jobs(existing.get("jobs", []))
        raise SystemExit(0)

    raw_jobs = fetch_rss_jobs(max_items=12)
    print(f"RSS üzerinden {len(raw_jobs)} ham kayıt bulundu.")

    if not raw_jobs:
        print("Yeni RSS kaydı bulunamadı; mevcut liste ve zaman damgası güncelleniyor.")
        save_jobs(existing.get("jobs", []))
        raise SystemExit(0)

    try:
        new_jobs = call_gemini(raw_jobs)
        if new_jobs:
            # Yeni ilanları üste ekle, tekrar eden URL'leri ayıkla
            seen_urls = set()
            merged = []
            for j in new_jobs + existing.get("jobs", []):
                u = j.get("url", "")
                if u and u in seen_urls:
                    continue
                if u:
                    seen_urls.add(u)
                merged.append(j)
            save_jobs(merged[:20])
            print(f"{len(new_jobs)} yeni ilan işlendi ve jobs.json güncellendi.")
        else:
            save_jobs(existing.get("jobs", []))
            print("Gemini boş liste döndürdü; mevcut ilanlar korundu.")
    except Exception as e:
        print(f"Gemini API hatası: {e}")
        save_jobs(existing.get("jobs", []))
