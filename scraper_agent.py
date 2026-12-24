import json
import os
import datetime
import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
import re

GEMINI_API_KEY = os.environ.get("LLM_API_KEY", "").strip()
API_HOST = "generativelanguage.googleapis.com"

PROFILE_SUMMARY = """
Aday: Orhun Özgür (27), İzmir Karşıyaka (Ankara ve Antalya deneyimi var).
Eğitim: İzmir Demokrasi Üniversitesi Biyomedikal Mühendisliği (2019-2023).
Diller: İngilizce (IELTS C1, YDS 82.5), Japonca (N4), Almanca (Temel).
Belgeler: TCESİS / TİTCK STE ve KDE yeterlilik belgeleri, TMMOB EMO İzmir Şubesi üyesi.
Deneyim:
- Biyomedikal Mühendisi (2026-2027): Tıbbi cihaz bakım, onarım, kalibrasyon koordinasyonu; çevrimdışı çalışan Python tabanlı karar destek, tarama ve eğitim yazılımları geliştirme; 3B modelleme/baskı ile prototipleme ve teknik raporlama.
- Hasvet A.Ş. / Inosante Medikal (2024-2025, Antalya): İş Geliştirme Uzm. Yrd. & Yönetici Asistanı (FUJIFILM, Randox, Mindray ile uluslararası ilişkiler, fuar/kongre organizasyonu, İngilizce-Türkçe çeviri, satış sonrası koordinasyon, MRP/forecast).
- Disera A.Ş. (2023-2024, İzmir): Saha Servis Mühendisi (laboratuvar analizörleri bakım/onarım/envanter).
- Medicana Hastanesi (2021, İzmir): Stajyer Biyomedikal Mühendisi.
Teknik Yetkinlikler: Python, C++, MATLAB, JavaScript, HTML/CSS, Excel, AutoCAD, SketchUp, DaVinci Resolve, yapay zekâ destekli geliştirme.
Hedef Roller: Aplikasyon uzmanı, ürün uzmanı, klinik satış/destek, Ar-Ge mühendisi (medikal), iş geliştirme (medikal), biyomedikal mühendisi, sağlık turizmi, yapay zekâ mühendisliği.
Öncelikli Şehirler: İzmir, Antalya, Ankara; sonra Uzaktan ve tüm Türkiye.
"""

SEARCH_QUERIES = [
    'site:freehire.me ("ürün uzmanı" OR "aplikasyon uzmanı" OR "biyomedikal") medikal',
    'site:biyomedikalik.com ("biyomedikal" OR "aplikasyon" OR "ürün uzmanı")',
    'site:kariyer.net ("biyomedikal mühendisi" OR "aplikasyon uzmanı" OR "ürün uzmanı") medikal',
    'site:kariyer.net ("sağlık turizmi" OR "klinik satış" OR "iş geliştirme") medikal',
    'site:linkedin.com/jobs ("Biyomedikal" OR "Application Specialist" OR "Product Specialist") Türkiye',
    'site:linkedin.com/jobs ("Ar-Ge" OR "Yapay Zeka" OR "AI") (medikal OR sağlık) Türkiye'
]

def fetch_rss_jobs(max_items=18):
    found = []
    seen_links = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    for query in SEARCH_QUERIES:
        encoded = urllib.parse.quote(query)
        rss_url = "https://" + "news.google.com/rss/search?q=" + encoded + "&hl=tr&gl=TR&ceid=TR:tr"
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
                q_low = query.lower()
                if "linkedin" in q_low:
                    source = "LinkedIn"
                elif "kariyer.net" in q_low:
                    source = "Kariyer.net"
                elif "freehire.me" in q_low:
                    source = "FreeHire"
                else:
                    source = "BiyomedikalIK"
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
    prompt = f"""Sen Orhun Özgür'ün iş ilanı ajansının yöneticisisin.
Aşağıdaki aday profilini ve RSS'ten toplanan ham ilan başlıklarını değerlendir. En fazla 8 yeni ve uygun ilan seç.

PUANLAMA (0-100):
- Rol uyumu: 40 puan
- Nitelik uyumu: 30 puan
- Şehir: 20 puan (İzmir/Antalya/Ankara: 20, Uzaktan: 15, diğerleri: 5)
- İlan netliği: 10 puan
- Teknik servis, bakım, onarım ağırlıklı ilanlarda service=true yap ve score değerini EN ÇOK 45 ile sınırla.
- Tekniker, stajyer veya puanı 30 altı ilanları hiç ekleme.

ÖNYAZI KURALLARI (Sadece puanı en yüksek 3 ilana yaz, diğerlerinde letter=""):
- 110-150 kelimelik, sade ve profesyonel Türkçe önyazı.
- ASLA askerî proje adı veya birlik/kurum adı (TSK, Sahra Sıhhiye, Etimesgut, HAMLE, S-AKVES vb.) YAZMA.
- Deneyimleri sivil ve teknik karşılıklarıyla anlat.

VERİ DÜRÜSTLÜĞÜ:
- Bulamadığın bilgiyi uydurma; bilinmeyen string alanları "" bırak, listeleri [] bırak.
- İlan metnini kopyalama; 1-2 sade cümleyle özetle.
- Sadece saf JSON döndür (markdown veya ```json etiketi yok).

Her ilan nesnesinde şu alanlar olsun:
id (kısa ascii-kebab-id), title, company, source, location, work_model ("Ofis" / "Hibrit" / "Uzaktan"),
category, posted_date ("{today_tr}"), deadline ("" veya YYYY-MM-DD),
score (0-100 tam sayı), service (true/false), url,
summary (2-3 kısa maddelik dizi),
have (adayda olan eşleşen yetkinlikler listesi),
missing (eksik veya şüpheli şartlar listesi),
check (doğrulanması gereken notlar listesi),
company_intel (nesne: reputation, owners, hq, salary_estimate),
portfolio (metin),
letter (110-150 kelimelik Türkçe önyazı veya "")

ADAY PROFİLİ:
{PROFILE_SUMMARY}

HAM İLANLAR:
{json.dumps(raw_jobs, ensure_ascii=False)}

Çıktı formatı:
{{ "jobs": [ ... ] }}
"""

    models_url = "https://" + API_HOST + "/v1beta/models?key=" + GEMINI_API_KEY
    with urllib.request.urlopen(models_url, timeout=15) as m_resp:
        models_data = json.loads(m_resp.read().decode("utf-8"))

    blocked = ("tts", "audio", "image", "imagen", "vision", "embedding", "live", "aqa", "robotics")
    available = [
        m["name"] for m in models_data.get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
        and not any(b in m["name"].lower() for b in blocked)
    ]

    # Flash modellerini öne al, diğer uygun metin modellerini arkaya ekle
    candidates = [m for m in available if "flash" in m.lower()] + [m for m in available if "flash" not in m.lower()]
    if not candidates:
        candidates = ["models/gemini-2.0-flash", "models/gemini-1.5-flash"]

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.25, "responseMimeType": "application/json"}
    }
    data = json.dumps(payload).encode("utf-8")

    last_err = None
    for model_name in candidates:
        print(f"Denenen model: {model_name}")
        endpoint = "https://" + API_HOST + "/v1beta/" + model_name + ":generateContent?key=" + GEMINI_API_KEY
        req = urllib.request.Request(
            endpoint,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
            text = re.sub(r"^```json\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
            parsed = json.loads(text)
            print(f"Başarılı model: {model_name}")
            return parsed.get("jobs", [])
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8")[:200]
            except Exception:
                pass
            print(f"Model başarısız ({model_name}): HTTP {e.code} {err_body}")
            last_err = e
        except Exception as e:
            print(f"Model başarısız ({model_name}): {e}")
            last_err = e

    raise RuntimeError(f"Hiçbir Gemini modeli yanıt vermedi. Son hata: {last_err}")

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

    raw_jobs = fetch_rss_jobs(max_items=18)
    print(f"RSS üzerinden {len(raw_jobs)} ham kayıt bulundu.")

    if not raw_jobs:
        print("Yeni RSS kaydı bulunamadı.")
        save_jobs(existing.get("jobs", []))
        raise SystemExit(0)

    try:
        new_jobs = call_gemini(raw_jobs)
        if new_jobs:
            seen_keys = set()
            merged = []
            for j in new_jobs + existing.get("jobs", []):
                key = f"{j.get('company','').lower()}|{j.get('title','').lower()}"
                url = j.get("url", "")
                if key in seen_keys or (url and url in seen_keys):
                    continue
                seen_keys.add(key)
                if url:
                    seen_keys.add(url)
                merged.append(j)
            merged.sort(key=lambda x: x.get("score", x.get("match_score", 0)), reverse=True)
            save_jobs(merged[:25])
            print(f"{len(new_jobs)} yeni ilan işlendi ve jobs.json güncellendi.")
        else:
            save_jobs(existing.get("jobs", []))
            print("Gemini boş liste döndürdü; mevcut ilanlar korundu.")
    except Exception as e:
        print(f"Gemini API hatası: {e}")
        save_jobs(existing.get("jobs", []))
