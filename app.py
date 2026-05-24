import random
import requests
import streamlit as st
from bs4 import BeautifulSoup

SITE_URL = st.secrets["SITE_URL"].rstrip("/")
USERNAME = st.secrets["WP_USERNAME"]
APP_PASSWORD = st.secrets["WP_APP_PASSWORD"]

auth = (USERNAME, APP_PASSWORD)

st.set_page_config(page_title="WordPress Article Updater", layout="wide")
st.title("WordPress Article Updater")
st.warning("هذه واجهة تجربة يدوية فقط. التشغيل اليومي يتم عبر GitHub Actions.")

def get_posts(per_page=10):
    url = f"{SITE_URL}/wp-json/wp/v2/posts"
    params = {
        "per_page": per_page,
        "status": "publish",
        "orderby": "modified",
        "order": "asc"
    }
    response = requests.get(url, params=params, auth=auth, timeout=30)
    if response.status_code != 200:
        st.error(f"فشل جلب المقالات: {response.status_code}")
        st.text(response.text)
        return []
    return response.json()

def extract_valid_paragraphs(html):
    soup = BeautifulSoup(html, "lxml")
    valid = []

    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True)

        if len(text) < 80:
            continue
        if len(text) > 700:
            continue
        if p.find("a"):
            continue
        if "الأسئلة الشائعة" in text or "FAQ" in text:
            continue

        valid.append(p)

    return soup, valid

def light_update_paragraph(text):
    additions = [
        " كما يُنصح بالتحقق من التفاصيل قبل الاعتماد عليها بشكل كامل.",
        " وقد تختلف بعض المعلومات بحسب التحديثات الأخيرة أو أوقات الزيارة.",
        " لذلك يفضّل مراجعة التفاصيل قبل اتخاذ القرار النهائي.",
        " كما أن التجربة قد تختلف من شخص لآخر بحسب التوقيت والخدمة.",
        " ويُنصح دائمًا بالتأكد من المعلومات عند التخطيط للزيارة.",
    ]

    addition = random.choice(additions)

    if addition in text:
        return text

    if text.endswith(".") or text.endswith("؟") or text.endswith("!"):
        return text + addition

    return text + "." + addition

def update_post(post_id, new_html):
    url = f"{SITE_URL}/wp-json/wp/v2/posts/{post_id}"
    return requests.post(url, json={"content": new_html}, auth=auth, timeout=30)

def refresh_sitemap(post_url):
    for url in [post_url, f"{SITE_URL}/sitemap_index.xml", f"{SITE_URL}/post-sitemap.xml"]:
        try:
            requests.get(url, timeout=15)
        except Exception:
            pass

posts = get_posts(per_page=10)

if not posts:
    st.stop()

post_options = {f'{post["id"]} - {post["title"]["rendered"]}': post for post in posts}
selected = st.selectbox("اختر مقالًا للتجربة", list(post_options.keys()))
post = post_options[selected]

st.subheader("رابط المقال")
st.write(post["link"])

soup, valid_paragraphs = extract_valid_paragraphs(post["content"]["rendered"])
st.write(f"عدد الفقرات المناسبة للتعديل: {len(valid_paragraphs)}")

if valid_paragraphs:
    chosen_p = random.choice(valid_paragraphs)
    old_text = chosen_p.get_text(" ", strip=True)
    new_text = light_update_paragraph(old_text)

    st.subheader("الفقرة قبل التعديل")
    st.write(old_text)

    st.subheader("الفقرة بعد التعديل")
    st.write(new_text)

    if st.button("تحديث المقال الآن"):
        chosen_p.string = new_text
        response = update_post(post["id"], str(soup))

        if response.status_code in [200, 201]:
            refresh_sitemap(post["link"])
            st.success("تم تحديث المقال بنجاح ✅")
            st.write(post["link"])
        else:
            st.error(f"فشل التحديث: {response.status_code}")
            st.text(response.text)
else:
    st.info("لا توجد فقرات مناسبة للتعديل.")
