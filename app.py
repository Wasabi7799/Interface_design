"""CL Taipei — bilingual Streamlit classified-site prototype."""
from __future__ import annotations

import html
import json
import os
import re
import time
import base64
from datetime import date, timedelta

import requests
import streamlit as st
import streamlit.components.v1 as components
from catalog import CATEGORIES, DISTRICTS, MAIN_CATEGORIES, MOCK_LISTINGS
from theme import PALETTES, inject_theme
import tracking as ui_tracking

st.set_page_config(page_title="CL Taipei", page_icon="CL", layout="wide")

ANALYTICS_EMAIL = "test@gmail.com"
ORIGINAL_SITE_URL = "https://taipei.craigslist.org/"
CONTACT_EMAIL = "B11317033@gemail.yuntech.edu.tw"
PRICE_SLIDER_MIN = 0
PRICE_SLIDER_MAX = 20_000
PRICE_SLIDER_STEP = 500

# 使用模式：user（一般登入）、test（免帳密測試）、root（預留外掛）
now_use = "user"
# 隱藏上方 Header、選單以及底部的 Footer
hide_streamlit_style = """
    <style>
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer:not(.site-footer) {visibility: hidden;}
    </style>
"""

st.markdown(hide_streamlit_style, unsafe_allow_html=True)

TEXT = {
"zh-TW": {"home":"首頁","tagline":"在台北找到你需要的","intro":"探索在地的住居、服務、工作與好物。","search":"搜尋","search_hint":"搜尋貼文","login":"登入","register":"註冊","logout":"登出","post":"刊登","account":"我的帳號","theme":"主題","language":"語言","light":"明亮","dark":"黑暗","english":"English","chinese":"中文","browse":"瀏覽分類","count_subs":"{count} 個子分類","latest":"最新公告","no_announcements":"目前沒有公告","about":"關於本站","terms":"服務條款","privacy":"隱私政策","subcategories":"子分類","topics":"討論主題","all_listings":"查看全部","results":"共 {count} 筆","keyword":"關鍵字","min_price":"最低價格","max_price":"最高價格","district":"地區","all_districts":"所有地區","sort":"排序","newest":"最新","price_low":"價格低到高","price_high":"價格高到低","nearest":"距離最近","clear":"清除篩選","load_more":"載入更多","no_results":"找不到符合條件的貼文","price":"價格","negotiable":"面議","location":"地點","published":"發佈","views":"瀏覽次數","favorite":"收藏","unfavorite":"移除收藏","contact":"聯絡賣家","share":"複製連結","report":"檢舉","sold":"已售出","expired":"已過期","active":"刊登中","draft":"草稿","seller":"賣家資訊","member_since":"加入時間","description":"描述","back":"返回列表","login_required":"請先登入以繼續此操作。","email":"Email","password":"密碼","remember":"記住我","invalid_login":"Email 或密碼不正確。","display_name":"顯示名稱","confirm_password":"確認密碼","agree_terms":"我同意服務條款","password_rule":"密碼至少 8 碼，且包含英文字母與數字。","password_mismatch":"兩次密碼輸入不一致。","favorites":"我的收藏","my_listings":"我的刊登","messages":"訊息","notifications":"通知","settings":"設定","save":"儲存","edit":"編輯","mark_sold":"標記售出","delete":"刪除","empty_favorites":"尚未收藏任何貼文","empty_listings":"尚無刊登","empty_messages":"目前沒有訊息","empty_notifications":"目前沒有通知","profile":"個人中心","new_listing":"刊登新貼文","category":"分類","subcategory":"子分類","title":"標題","title_hint":"4–80 字","description_hint":"2–400 字","negotiable_check":"面議","images":"圖片","contact_method":"聯絡方式","internal_message":"站內私訊","show_email":"顯示 Email","save_draft":"儲存草稿","publish":"發佈","published_success":"貼文已成功發佈。","draft_success":"草稿已儲存。","form_error":"請檢查欄位內容後再試一次。","image_error":"圖片必須為 jpg、png 或 webp，且每張不超過 5MB。","report_reason":"檢舉原因","report_note":"補充說明（選填）","report_sent":"已收到檢舉。","send":"送出","message_hint":"輸入訊息（1–1000 字）","message_sent":"訊息已送出。","not_found":"找不到此頁面","not_available":"此貼文已下架","login_success":"登入成功。","register_success":"註冊成功，請至信箱完成驗證。","status":"狀態","search_results":"「{query}」的搜尋結果","search_advice":"請檢查拼字、減少關鍵字，或改為瀏覽分類。","settings_saved":"偏好已儲存。","email_notification":"Email 通知","save_preferences":"儲存偏好","copyright":"CL Taipei 分類資訊平台","report_spam":"垃圾訊息","report_scam":"詐騙","report_inappropriate":"不當內容","report_category":"錯誤分類","report_other":"其他"},
"en": {"home":"Home","tagline":"Find what you need in Taipei","intro":"Explore local housing, services, jobs, and finds.","search":"Search","search_hint":"Search listings","login":"Log in","register":"Sign up","logout":"Log out","post":"Post","account":"My account","theme":"Theme","language":"Language","light":"Light","dark":"Dark","english":"English","chinese":"中文","browse":"Browse categories","count_subs":"{count} subcategories","latest":"Latest announcements","no_announcements":"No announcements at the moment","about":"About","terms":"Terms","privacy":"Privacy","subcategories":"Subcategories","topics":"Discussion topics","all_listings":"View all","results":"{count} results","keyword":"Keyword","min_price":"Minimum price","max_price":"Maximum price","district":"District","all_districts":"All districts","sort":"Sort","newest":"Newest","price_low":"Price: low to high","price_high":"Price: high to low","nearest":"Nearest","clear":"Clear filters","load_more":"Load more","no_results":"No matching listings","price":"Price","negotiable":"Negotiable","location":"Location","published":"Published","views":"Views","favorite":"Save","unfavorite":"Remove saved","contact":"Contact seller","share":"Copy link","report":"Report","sold":"Sold","expired":"Expired","active":"Active","draft":"Draft","seller":"Seller","member_since":"Member since","description":"Description","back":"Back to results","login_required":"Please log in to continue.","email":"Email","password":"Password","remember":"Remember me","invalid_login":"Email or password is incorrect.","display_name":"Display name","confirm_password":"Confirm password","agree_terms":"I agree to the Terms","password_rule":"Use at least 8 characters, including letters and numbers.","password_mismatch":"Passwords do not match.","favorites":"Saved","my_listings":"My listings","messages":"Messages","notifications":"Notifications","settings":"Settings","save":"Save","edit":"Edit","mark_sold":"Mark sold","delete":"Delete","empty_favorites":"No saved listings yet","empty_listings":"No listings yet","empty_messages":"No messages yet","empty_notifications":"No notifications yet","profile":"Profile","new_listing":"Create listing","category":"Category","subcategory":"Subcategory","title":"Title","title_hint":"4–80 characters","description_hint":"2–400 characters","negotiable_check":"Negotiable","images":"Images","contact_method":"Contact method","internal_message":"Internal message","show_email":"Show email","save_draft":"Save draft","publish":"Publish","published_success":"Your listing is published.","draft_success":"Your draft is saved.","form_error":"Please check the fields and try again.","image_error":"Images must be jpg, png, or webp and no larger than 5MB each.","report_reason":"Report reason","report_note":"Additional information (optional)","report_sent":"Your report has been received.","send":"Send","message_hint":"Write a message (1–1000 characters)","message_sent":"Message sent.","not_found":"Page not found","not_available":"This listing is unavailable","login_success":"Logged in.","register_success":"Account created. Please verify your email.","status":"Status","search_results":"Results for “{query}”","search_advice":"Check spelling, use fewer keywords, or browse a category.","settings_saved":"Preferences saved.","email_notification":"Email notifications","save_preferences":"Save preferences","copyright":"CL Taipei classifieds","report_spam":"Spam","report_scam":"Scam","report_inappropriate":"Inappropriate content","report_category":"Wrong category","report_other":"Other"}}

def init():
    p = st.query_params
    st.session_state.setdefault("lang", str(p.get("lang", "zh-TW")) if str(p.get("lang", "zh-TW")) in TEXT else "zh-TW")
    st.session_state.setdefault("theme", str(p.get("theme", "light")) if str(p.get("theme", "light")) in {"light", "dark"} else "light")
    for key, value in {
        "user": None, "favorites": set(), "drafts": [], "created": [],
        "pending": None, "history": [], "access_token": None,
        "refresh_token": None, "api_error": None,
        "test_feedback": [],
    }.items():
        st.session_state.setdefault(key, value)

    # 測試模式啟動時直接建立測試使用者，不需要進入登入頁
    if now_use == "test" and not st.session_state.get("user"):
        st.session_state["user"] = {
            "id": "test-user",
            "email": "test@example.local",
            "name": "測試使用者",
            "mode": "test",
        }

def t(key, **data): return (TEXT[st.session_state["lang"]].get(key) or TEXT["zh-TW"].get(key) or "").format(**data)

def can_view_analytics():
    user = st.session_state.get("user") or {}
    return (user.get("email") or "").strip().casefold() == ANALYTICS_EMAIL

def action_guard(key: str, seconds: float = 4.0) -> bool:
    """Block repeated submit/click actions for a short window."""
    now = time.time()
    last = float(st.session_state.get(key, 0) or 0)
    if now - last < seconds:
        return False
    st.session_state[key] = now
    return True
def route(*, track_nav=True, **data):
    if track_nav and st.session_state.get("track_session_id"):
        ui_tracking.track(
            "nav_click",
            st.session_state.get("track_page") or "unknown",
            target_id=str(data.get("id") or data.get("sub") or data.get("category") or ""),
            data={
                key: str(value)
                for key, value in data.items()
                if key in {"page", "category", "sub", "id"} and value not in (None, "")
            },
        )
    data = {"theme":st.session_state["theme"], "lang":st.session_state["lang"], **{k:v for k,v in data.items() if v not in (None,"")}}
    st.query_params.clear(); st.query_params.update(data); st.rerun()
def subs(parent): return [x for x in CATEGORIES if x["parent_slug"] == parent]
def cname(slug):
    field = "name_zh" if st.session_state["lang"] == "zh-TW" else "name_en"
    for x in MAIN_CATEGORIES:
        if x[0] == slug: return x[2] if field == "name_zh" else x[1]
    for x in CATEGORIES:
        if x["slug"] == slug: return x[field]
    return slug
def price(v): return t("negotiable") if v is None else f"NT${v:,.0f}"
def all_listings(): return list(st.session_state["created"])


def api_base_url():
    """Return the optional deployed Django API address without exposing secrets."""
    try:
        configured = st.secrets.get("API_BASE_URL", "")
    except Exception:
        configured = ""
    return (configured or os.getenv("CL_TAIPEI_API_BASE_URL", "")).rstrip("/")


def api_enabled():
    return bool(api_base_url())


def api_items(payload):
    """DRF pagination returns results, while unpaginated responses are lists."""
    if isinstance(payload, dict):
        return payload.get("results", [])
    return payload if isinstance(payload, list) else []


def api_listing(item):
    """Map the Django ListingSerializer response to this UI's stable card shape."""
    seller = item.get("seller") or {}
    return {
        "id": str(item.get("id", "")),
        "category": item.get("category", ""),
        "sub": item.get("sub", ""),
        "title": item.get("title", ""),
        "description": item.get("description", ""),
        "price": item.get("price"),
        "district": item.get("district", ""),
        "created": item.get("created", ""),
        "status": item.get("status", "active"),
        "seller": seller.get("display_name", ""),
        "seller_id": seller.get("id"),
        "views": item.get("views", 0),
        "is_favorited": bool(item.get("is_favorited")),
        "cover_image": item.get("cover_image"),
        "contact_method": item.get("contact_method", "internal"),
        "show_email": bool(item.get("show_email")),
    }


def api_request(method, path, *, params=None, payload=None, files=None):
    """Make an authenticated request and refresh an expired access token once."""
    base = api_base_url()
    if not base:
        return None
    url = f"{base}/{path.lstrip('/')}"

    def send(access_token=None):
        headers = {"Accept": "application/json"}
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        request_kwargs = {"headers": headers, "params": params, "timeout": 12}
        if files is not None:
            request_kwargs["data"] = payload or {}
            request_kwargs["files"] = files
        elif payload is not None:
            request_kwargs["json"] = payload
        return requests.request(method, url, **request_kwargs)

    try:
        response = send(st.session_state.get("access_token"))
        if response.status_code == 401 and st.session_state.get("refresh_token"):
            refresh = requests.post(
                f"{base}/auth/refresh/",
                json={"refresh": st.session_state["refresh_token"]},
                timeout=12,
            )
            if refresh.ok:
                st.session_state["access_token"] = refresh.json().get("access")
                response = send(st.session_state["access_token"])
        if response.status_code == 204:
            st.session_state["api_error"] = None
            return {}
        if not response.ok:
            detail = {}
            if response.headers.get("content-type", "").startswith("application/json"):
                try:
                    detail = response.json()
                except ValueError:
                    detail = {}
            if isinstance(detail, dict):
                st.session_state["api_error"] = detail.get("detail") or detail or response.status_code
            elif isinstance(detail, list):
                st.session_state["api_error"] = detail[0] if detail else response.status_code
            else:
                st.session_state["api_error"] = detail or response.status_code
            return None
        st.session_state["api_error"] = None
        return response.json()
    except requests.RequestException:
        st.session_state["api_error"] = "unavailable"
        return None


def remote_listings(**filters):
    if not api_enabled():
        return None
    payload = api_request("GET", "listings/", params={key: value for key, value in filters.items() if value not in (None, "")})
    return None if payload is None else [api_listing(item) for item in api_items(payload)]


def registration_error_message(detail):
    """Translate expected registration API failures into useful form feedback."""
    if detail == "unavailable":
        return t("register_unavailable")

    if isinstance(detail, dict):
        messages = []
        for value in detail.values():
            messages.extend(value if isinstance(value, list) else [value])
        message = " ".join(str(value) for value in messages)
    elif isinstance(detail, list):
        message = " ".join(str(value) for value in detail)
    else:
        message = str(detail or "")

    normalized = message.casefold()
    if "unable to register" in normalized or "already exists" in normalized or "duplicate" in normalized:
        return t("register_duplicate")
    if "similar" in normalized:
        return t("password_similar")
    if "too common" in normalized:
        return t("password_common")
    if "password" in normalized and any(
        word in normalized for word in ("short", "numeric", "letters and numbers", "at least")
    ):
        return t("password_rule")
    if "429" in normalized or "throttl" in normalized or "rate limit" in normalized:
        return t("register_throttled")
    return t("register_error")


def cached_remote_listings(cache_key, **filters):
    """Reuse the last committed listing query while filter widgets are edited."""
    if st.session_state.get("remote_listing_cache_key") == cache_key:
        return st.session_state.get("remote_listing_cache")
    rows = remote_listings(**filters)
    if rows is not None:
        st.session_state["remote_listing_cache_key"] = cache_key
        st.session_state["remote_listing_cache"] = rows
    return rows


def public_listing_count():
    if not api_enabled():
        return len(all_listings())
    payload = api_request("GET", "listings/", params={"page_size": 1})
    if isinstance(payload, dict) and isinstance(payload.get("count"), int):
        return payload["count"]
    return None

def announcements():
    """Fetch announcements from the Django REST API."""
    if not api_enabled():
        return []
    payload = api_request("GET", "announcements/", params={"page_size": 5})
    if payload is None:
        return []
    rows = []
    for item in api_items(payload):
        rows.append((
            item.get("title", ""),
            item.get("content", ""),
            item.get("date") or item.get("created_at", "")[:10],
        ))
    return rows

#Language：中、英
TEXT["zh-TW"].update(
    {
        "open_listing": "查看貼文",
        "image_upload_hint": "選填，限 1 張 JPG、PNG 或 WebP，檔案不可超過 5MB。",
        "listing_count_unavailable": "貼文數暫時無法取得",
        "current_cover_image": "目前封面圖片",
        "replace_cover_image": "更換封面圖片",
        "remove_cover_image": "移除封面圖片",
        "filters": "篩選條件",
        "hero_eyebrow": "台北 · 城市佈告欄",
        "hero_stat_categories": "主分類",
        "post_tips": "刊登小提醒",
        "checklist": "送出前確認",
        "seller_info": "賣家資訊",
        "back_home": "回到首頁",
        "login_subtitle": "登入後即可收藏、刊登與聯絡賣家。",
        "register_subtitle": "建立帳號，開始在城市佈告欄交流。",
        "register_duplicate": "這個 Email 可能已註冊，請登入或改用其他 Email。",
        "register_unavailable": "目前無法連線至註冊服務，請稍後再試。",
        "register_throttled": "註冊嘗試過於頻繁，請稍後再試。",
        "register_error": "註冊未成功，請確認 Email 格式與密碼條件後再試。",
        "password_common": "密碼過於常見，請改用較不容易猜到的密碼。",
        "password_similar": "密碼不可與顯示名稱或 Email 太相似。",
        "no_account": "還沒有帳號？",
        "have_account": "已經有帳號？",
        "thousand": "千",
        "thousand_hint": "乘以 1,000",
        "price_range": "價格範圍",
        "tag_filter": "標籤選擇",
        "views_label": "瀏覽",
        "link_copied": "已複製連結",
        "history": "歷史紀錄",
        "empty_history": "目前沒有歷史紀錄",
        "hot_listings": "熱門貼文",
        "feedback": "使用者回饋",
        "feedback_type": "回饋類型",
        "feedback_suggestion": "功能建議",
        "feedback_bug": "錯誤回報",
        "feedback_experience": "使用體驗",
        "feedback_other": "其他",
        "feedback_rating": "整體使用體驗",
        "feedback_content": "回饋內容",
        "feedback_hint": "請描述你的問題或建議……",
        "feedback_submit": "送出回饋",
        "feedback_success": "回饋已成功送出。",
        "feedback_empty": "尚未提交任何回饋",
        "feedback_page": "使用者回饋",
        "feedback_page_sub": "按讚、倒讚並留下意見，協助我們改善介面。",
        "like": "按讚",
        "dislike": "倒讚",
        "page_rated": "你要評價哪個頁面？",
        "your_name": "姓名（選填）",
        "group_optional": "組別（選填）",
        "feedback_thanks": "感謝你的回饋！",
        "feedback_required": "請選擇評價並填寫意見。",
        "analytics": "使用統計",
        "analytics_sub": "依事件紀錄整理的操作次數、停留時間與回饋統計。",
        "analytics_start": "開始日期",
        "analytics_end": "結束日期",
        "analytics_refresh": "重新整理",
        "analytics_events": "事件總數",
        "analytics_sessions": "工作階段",
        "analytics_views": "頁面瀏覽",
        "analytics_dwell": "平均停留（秒）",
        "analytics_likes": "按讚數",
        "analytics_dislikes": "倒讚數",
        "analytics_by_page": "各頁面操作次數",
        "analytics_dwell_by_page": "各頁面平均停留（秒）",
        "analytics_by_type": "各功能使用次數",
        "analytics_feedback_by_page": "各頁面按讚 / 倒讚",
        "analytics_no_data": "此區間尚無資料，先到網站操作幾次再回來看。",
        "analytics_error": "無法取得統計資料，請確認後端 API 已連線。",
        "analytics_insight": "觀察與建議",
    }
)
TEXT["en"].update(
    {
        "open_listing": "View listing",
        "image_upload_hint": "Optional: upload one JPG, PNG, or WebP image up to 5 MB.",
        "listing_count_unavailable": "Listing count is temporarily unavailable",
        "current_cover_image": "Current cover image",
        "replace_cover_image": "Replace cover image",
        "remove_cover_image": "Remove cover image",
        "filters": "Filters",
        "hero_eyebrow": "Taipei · City Bulletin",
        "hero_stat_categories": "main categories",
        "post_tips": "Posting tips",
        "checklist": "Before you publish",
        "seller_info": "Seller information",
        "back_home": "Back home",
        "login_subtitle": "Log in to save listings, post, and contact sellers.",
        "register_subtitle": "Create an account to join the city board.",
        "register_duplicate": "This email may already be registered. Log in or use another email.",
        "register_unavailable": "The registration service is unavailable. Please try again later.",
        "register_throttled": "Too many registration attempts. Please try again later.",
        "register_error": "Registration failed. Check the email format and password requirements.",
        "password_common": "That password is too common. Choose a less predictable password.",
        "password_similar": "The password must not be too similar to your name or email.",
        "no_account": "Don't have an account?",
        "have_account": "Already have an account?",
        "thousand": "Thousands",
        "thousand_hint": "multiply by 1,000",
        "price_range": "Price range",
        "tag_filter": "Tag filter",
        "views_label": "views",
        "link_copied": "Link copied",
        "history": "History",
        "empty_history": "No browsing history yet",
        "hot_listings": "Trending",
        "feedback": "User Feedback",
        "feedback_type": "Feedback Type",
        "feedback_suggestion": "Feature Suggestion",
        "feedback_bug": "Bug Report",
        "feedback_experience": "User Experience",
        "feedback_other": "Other",
        "feedback_rating": "Overall Experience",
        "feedback_content": "Feedback Content",
        "feedback_hint": "Describe your problem or suggestion...",
        "feedback_submit": "Submit Feedback",
        "feedback_success": "Feedback submitted successfully.",
        "feedback_empty": "No feedback submitted yet",
        "feedback_page": "User Feedback",
        "feedback_page_sub": "Like or dislike a page and leave a comment to help us improve.",
        "like": "Like",
        "dislike": "Dislike",
        "page_rated": "Which page are you rating?",
        "your_name": "Name (optional)",
        "group_optional": "Group (optional)",
        "feedback_thanks": "Thanks for your feedback!",
        "feedback_required": "Please choose a rating and write a comment.",
        "analytics": "Usage Analytics",
        "analytics_sub": "Clicks, dwell time, and feedback aggregated from recorded events.",
        "analytics_start": "Start date",
        "analytics_end": "End date",
        "analytics_refresh": "Refresh",
        "analytics_events": "Events",
        "analytics_sessions": "Sessions",
        "analytics_views": "Page views",
        "analytics_dwell": "Avg dwell (s)",
        "analytics_likes": "Likes",
        "analytics_dislikes": "Dislikes",
        "analytics_by_page": "Events by page",
        "analytics_dwell_by_page": "Average dwell by page (s)",
        "analytics_by_type": "Usage by event type",
        "analytics_feedback_by_page": "Likes / dislikes by page",
        "analytics_no_data": "No data in this range yet. Browse the site and come back.",
        "analytics_error": "Could not load analytics. Check that the API is connected.",
        "analytics_insight": "Observations",
    }
)

def style():
    inject_theme(st.session_state["theme"])

def alt_name(slug):
    field = "name_en" if st.session_state["lang"] == "zh-TW" else "name_zh"
    for item in MAIN_CATEGORIES:
        if item[0] == slug:
            return item[1] if field == "name_en" else item[2]
    for item in CATEGORIES:
        if item["slug"] == slug:
            return item[field]
    return slug

def cat_icon(slug):
    for item in MAIN_CATEGORIES:
        if item[0] == slug:
            return item[3]
    return "•"

def status_class(value):
    return value if value in {"active", "sold", "expired", "draft"} else "active"

def reroute_same():
    data = {
        key: value
        for key, value in st.query_params.items()
        if key not in {"theme", "lang"}
    }
    data.setdefault("page", "home")
    route(track_nav=False, **data)

def topbar():
    with st.container(key="topbar"):
        row = st.columns([3.2, 0.95, 0.95, 1.7], gap="small", vertical_alignment="center")
        with row[0]:
            if st.button("craigslist", key="brand_home", type="tertiary", help=t("home")):
                route(page="home")
        with row[1]:
            theme_choice = st.selectbox(
                t("theme"),
                [t("light"), t("dark")],
                index=0 if st.session_state["theme"] == "light" else 1,
                label_visibility="collapsed",
                key="theme_pick",
            )
            wanted_theme = "light" if theme_choice == t("light") else "dark"
            if wanted_theme != st.session_state["theme"]:
                st.session_state["theme"] = wanted_theme
                reroute_same()
        with row[2]:
            lang_choice = st.selectbox(
                t("language"),
                [t("chinese"), t("english")],
                index=0 if st.session_state["lang"] == "zh-TW" else 1,
                label_visibility="collapsed",
                key="lang_pick",
            )
            wanted_lang = "zh-TW" if lang_choice == t("chinese") else "en"
            if wanted_lang != st.session_state["lang"]:
                st.session_state["lang"] = wanted_lang
                reroute_same()
        with row[3]:
            actions = st.columns([1, 1], gap="small")
            with actions[0]:
                if st.session_state["user"]:
                    if st.button(t("post"), key="top_post", type="primary", width="stretch"):
                        route(page="post")
                else:
                    if st.button(t("login"), key="top_login", width="stretch"):
                        route(page="login")
            with actions[1]:
                if st.session_state["user"]:
                    if st.button(t("account"), key="top_account", width="stretch"):
                        route(page="me")
                else:
                    if st.button(t("register"), key="top_register", width="stretch"):
                        route(page="register")

        # 醒目的快速搜尋區：左側放大鏡圖示＋主題色直線標記
        st.markdown(
            """
            <div class="quick-search-heading">
              <span class="quick-search-mark"></span>
              <span class="quick-search-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" role="img">
                  <circle cx="10.8" cy="10.8" r="6.8"></circle>
                  <path d="m16 16 5 5"></path>
                </svg>
              </span>
              <span class="quick-search-title">搜尋貼文</span>
              <span class="quick-search-subtitle">SEARCH LISTINGS</span>
            </div>
            <style>
              .quick-search-heading {
                display:flex; align-items:center; gap:11px;
                margin: 8px 0 10px; padding: 4px 0 4px 2px;
              }
              .quick-search-mark {
                display:block; width:5px; height:30px; flex:0 0 5px;
                border-radius:99px; background:#B7462E;
              }
              .quick-search-icon {
                width:32px; height:32px; display:flex; align-items:center;
                justify-content:center; border-radius:50%;
                background:rgba(183,70,46,.11); color:#B7462E;
              }
              .quick-search-icon svg {
                width:19px; height:19px; fill:none; stroke:currentColor;
                stroke-width:2; stroke-linecap:round; stroke-linejoin:round;
              }
              .quick-search-title {
                font-size:18px; font-weight:750; letter-spacing:.04em;
                color:var(--text-color, inherit);
              }
              .quick-search-subtitle {
                margin-left:3px; font-size:10px; letter-spacing:.13em;
                font-weight:650; color:var(--secondary-text-color, #888);
              }
              @media (max-width: 640px) {
                .quick-search-subtitle { display:none; }
                .quick-search-heading { margin-top:6px; }
              }
            </style>
            """,
            unsafe_allow_html=True,
        )
        with st.form("quick_search", border=False):
            search_row = st.columns([7, 1.35], gap="small", vertical_alignment="center")
            with search_row[0]:
                query = st.text_input(
                    t("search"), placeholder=t("search_hint"), label_visibility="collapsed"
                )
            with search_row[1]:
                submitted = st.form_submit_button(
                    t("search"), type="primary", width="stretch"
                )
            if submitted:
                route(page="search", q=query.strip()[:100])

def footer():
    contact_href = f"mailto:{html.escape(CONTACT_EMAIL, quote=True)}" if CONTACT_EMAIL else "#"
    st.markdown(
        f"""
        <footer class="site-footer">
          <div class="foot-brand">
            <div class="foot-mark">CL</div>
            <div>
              <strong>CL Taipei</strong>
              <p>{html.escape(t("intro"))}</p>
            </div>
          </div>
          <div class="foot-links">
            <a href="{ORIGINAL_SITE_URL}" target="_blank" rel="noopener noreferrer">原網站</a>
            <a href="{contact_href}">聯絡我們</a>
            <span>僅作課堂使用，非官方網站，不接受私人訂單</span>
          </div>
          <div class="foot-meta">{html.escape(t("copyright"))}</div>
        </footer>
        """,
        unsafe_allow_html=True,
    )

def section_head(title, meta=""):
    st.markdown(
        f"<div class='section-head'><h2>{html.escape(title)}</h2>"
        f"<div class='rule'></div><span class='section-meta'>{html.escape(meta)}</span></div>",
        unsafe_allow_html=True,
    )

def crumb_key(index, target):
    raw = f"{index}-{target.get('page', '')}-{target.get('category', '')}-{target.get('sub', '')}-{target.get('id', '')}"
    return "crumb_" + re.sub(r"[^0-9A-Za-z_-]+", "_", raw)

def crumbs(*parts):
    with st.container(horizontal=True, key="crumbs", gap="small", vertical_alignment="center"):
        for index, part in enumerate(parts):
            if index:
                st.markdown("<span class='crumb-sep'>/</span>", unsafe_allow_html=True)
            if isinstance(part, tuple):
                label, target = part
            else:
                label, target = part, None
            if target is None:
                st.markdown(
                    f"<span class='crumb-current'>{html.escape(label)}</span>",
                    unsafe_allow_html=True,
                )
            elif st.button(
                label,
                key=crumb_key(index, target),
                type="tertiary",
            ):
                route(**target)

def page_head(title, eyebrow="", subtitle="", badge=""):
    badge_html = f"<span class='count-badge'>{html.escape(badge)}</span>" if badge else ""
    eyebrow_html = f"<p class='eyebrow'>{html.escape(eyebrow)}</p>" if eyebrow else ""
    subtitle_html = f"<p class='page-sub'>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f"<div class='page-head'><div>{eyebrow_html}<h1>{html.escape(title)}</h1>"
        f"{subtitle_html}</div>{badge_html}</div>",
        unsafe_allow_html=True,
    )

def empty_state(message, icon="◌"):
    st.markdown(
        f"<div class='empty'><span class='empty-ico'>{html.escape(icon)}</span>"
        f"<p>{html.escape(message)}</p></div>",
        unsafe_allow_html=True,
    )
    
def require_login(action, target):
    
    if st.session_state["user"]:
        return True
    st.session_state["pending"] = (action, target)
    st.info(t("login_required"))
    route(page="login")
    return False
    

def favorite(listing_id, key):
    saved = listing_id in st.session_state["favorites"]
    if st.button(
        t("unfavorite") if saved else t("favorite"),
        key=key,
        type="tertiary" if saved else "secondary",
        width="stretch",
    ):
        if require_login("favorite", listing_id):
            if api_enabled():
                result = api_request(
                    "DELETE" if saved else "POST",
                    f"listings/{listing_id}/favorite/",
                )
                if result is None:
                    st.error(t("form_error"))
                    return
            st.session_state["favorites"].symmetric_difference_update({listing_id})
            ui_tracking.track(
                "favorite",
                st.session_state.get("track_page") or "unknown",
                target_id=listing_id,
                data={"listing_id": str(listing_id), "action": "remove" if saved else "add"},
            )
            st.rerun()

def copy_link_button(url):
    palette = PALETTES.get(st.session_state["theme"], PALETTES["light"])
    fallback_url = json.dumps(url or "", ensure_ascii=False)
    button_text = json.dumps(t("share"), ensure_ascii=False)
    copied_text = json.dumps(t("link_copied"), ensure_ascii=False)
    components.html(
        f"""
        <style>
        html,body{{margin:0;background:transparent;}}
        #copy-link{{
          width:100%;height:38px;border:1px solid {palette['border']};border-radius:8px;
          background:transparent;color:{palette['text']};cursor:pointer;
          font:500 14px/1 Inter,"Noto Sans TC",system-ui,sans-serif;
          transition:background .16s ease,border-color .16s ease,color .16s ease;
        }}
        #copy-link:hover{{border-color:{palette['primary']};color:{palette['primary']};background:{palette['soft']};}}
        </style>
        <button id="copy-link" type="button">{html.escape(t("share"))}</button>
        <script>
        const fallbackUrl = {fallback_url};
        const button = document.getElementById("copy-link");
        const original = {button_text};
        const copied = {copied_text};
        function parentUrl() {{
          try {{ return window.parent.location.href; }}
          catch (error) {{ return fallbackUrl || document.referrer; }}
        }}
        async function writeClipboard(text) {{
          if (navigator.clipboard && window.isSecureContext) {{
            await navigator.clipboard.writeText(text);
            return;
          }}
          const area = document.createElement("textarea");
          area.value = text;
          area.style.position = "fixed";
          area.style.opacity = "0";
          document.body.appendChild(area);
          area.select();
          document.execCommand("copy");
          area.remove();
        }}
        button.addEventListener("click", async () => {{
          try {{
            await writeClipboard(parentUrl() || fallbackUrl);
            button.textContent = copied;
          }} catch (error) {{
            button.textContent = copied;
          }}
          setTimeout(() => {{ button.textContent = original; }}, 1600);
        }});
        </script>
        """,
        height=44,
        scrolling=False,
    )

def category_card(index, item):
    slug, english, chinese, icon = item
    main, other = (chinese, english) if st.session_state["lang"] == "zh-TW" else (english, chinese)
    preview = subs(slug)[:6]
    sub_chips = "".join(
        f"<span>{html.escape(cname(sub['slug']))}</span>" for sub in preview
    )
    with st.container(border=True, key=f"catcard_{slug}"):
        st.markdown(
            f"<div class='cat-top'><span class='cat-num'>{index + 1:02d}</span>"
            f"<span class='cat-ico'>{html.escape(icon)}</span></div>"
            f"<div class='cat-title'>{html.escape(main)}</div>"
            f"<p class='cat-en'>{html.escape(other)}</p>"
            f"<div class='cat-foot'><span>{html.escape(t('count_subs', count=len(subs(slug))))}</span>"
            f"<span class='cat-cta'>{html.escape(t('browse'))} →</span></div>"
            f"<div class='cat-subs'><p class='cat-subs-title'>{html.escape(t('subcategories'))}</p>"
            f"<div class='cat-subs-list'>{sub_chips}</div></div>",
            unsafe_allow_html=True,
        )
        if st.button(f"{t('browse')} →", key=f"catbtn_{slug}", type="tertiary"):
            route(page="category", category=slug)

def home():
    total_subs = sum(len(subs(item[0])) for item in MAIN_CATEGORIES)
    listing_count = public_listing_count()
    listing_count_label = (
        t("results", count=listing_count)
        if listing_count is not None else t("listing_count_unavailable")
    )
    st.markdown(
        f"""
        <section class="hero">
          <p class="hero-eyebrow">{html.escape(t("hero_eyebrow"))}</p>
          <h1>{html.escape(t("tagline"))}</h1>
          <p class="hero-lede">{html.escape(t("intro"))}</p>
          <div class="hero-chips">
            <span class="chip"><strong>{len(MAIN_CATEGORIES)}</strong>{html.escape(t("hero_stat_categories"))}</span>
            <span class="chip"><strong>{total_subs}</strong>{html.escape(t("subcategories"))}</span>
            <span class="chip">{html.escape(listing_count_label)}</span>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    section_head(t("latest"), t("notifications"))
    with st.container(border=True, key="notice-board"):
        rows = announcements()
        if not rows:
            st.info(t("no_announcements"))
        for title, content, created_at in rows:
            st.markdown(
                f"<div class='notice'><span class='badge'>{html.escape(str(created_at)[:10])}</span>"
                f"<div><div class='listing-title'>{html.escape(str(title))}</div>"
                f"<p class='desc-snippet'>{html.escape(str(content))}</p></div></div>",
                unsafe_allow_html=True,
            )

    section_head(t("browse"), t("count_subs", count=total_subs))
    grid = [
        st.columns([1.28, 1, 1, 1], gap="medium"),
        st.columns([1, 1, 1.28, 1], gap="medium"),
    ]
    for index, item in enumerate(MAIN_CATEGORIES):
        with grid[index // 4][index % 4]:
            category_card(index, item)

    section_head(t("hot_listings"), "🔥")
    hot_remote = remote_listings(ordering="-views") if api_enabled() else None
    hot_rows = hot_remote[:3] if hot_remote is not None else sorted(
        all_listings(), key=lambda x: x.get("views", 0), reverse=True
    )[:3]
    if hot_rows:
        for row in hot_rows:
            card(row, ns="hot")
    else:
        empty_state(t("no_results"), "🔥")

def category_page(cat):
    if cat not in {item[0] for item in MAIN_CATEGORIES}:
        return not_found()
    items = subs(cat)
    count = len([row for row in all_listings() if row["category"] == cat])
    crumbs((t("home"), {"page": "home"}), cname(cat))
    page_head(
        cname(cat),
        eyebrow=alt_name(cat),
        subtitle=t("topics") if cat == "discussion-forums" else t("subcategories"),
        badge=t("results", count=count),
    )
    columns = st.columns(3, gap="medium")
    for index, item in enumerate(items):
        with columns[index % 3]:
            with st.container(border=True, key=f"subcard_{cat}_{item['slug']}"):
                st.markdown(
                    f"<div class='cat-top'><span class='cat-num'>{index + 1:02d}</span></div>"
                    f"<div class='cat-title'>{html.escape(cname(item['slug']))}</div>"
                    f"<p class='cat-en'>{html.escape(alt_name(item['slug']))}</p>"
                    f"<div class='cat-foot'><span class='cat-cta'>{html.escape(t('browse'))} →</span></div>",
                    unsafe_allow_html=True,
                )
                if st.button(
                    f"{t('browse')} →",
                    key=f"subbtn_{cat}_{item['slug']}",
                    type="tertiary",
                ):
                    route(page="list", category=cat, sub=item["slug"])
    if st.button(t("all_listings"), key="all_in_cat", type="primary"):
        route(page="list", category=cat)

def matches(cat=None, sub=None, q="", district="", low=None, high=None):
    out = []
    needle = q.lower().strip()
    districts = {item for item in str(district).split(",") if item}
    for row in all_listings():
        if cat and row["category"] != cat or sub and row["sub"] != sub:
            continue
        if districts and row["district"] not in districts:
            continue
        if needle and needle not in (row["title"] + " " + row["description"]).lower():
            continue
        if low is not None and (row["price"] is None or row["price"] < low):
            continue
        if high is not None and (row["price"] is None or row["price"] > high):
            continue
        out.append(row)
    return out

def listing_list(cat=None, sub=None, q=""):
    heading = " / ".join([cname(item) for item in (cat, sub) if item])
    if heading:
        parts = [(t("home"), {"page": "home"})]
        if cat:
            parts.append((cname(cat), {"page": "category", "category": cat}))
        if sub:
            parts.append((cname(sub), {"page": "list", "category": cat, "sub": sub}))
        crumbs(*parts)
    params = st.query_params
    max_units = PRICE_SLIDER_MAX
    initial_q = q or str(params.get("q", ""))
    try:
        initial_low = int(str(params.get("low", "0")) or 0)
    except ValueError:
        initial_low = 0
    try:
        initial_high = int(str(params.get("high", "9999999")) or 9999999)
    except ValueError:
        initial_high = 9999999
    initial_district = str(params.get("district", ""))
    initial_districts = [item for item in initial_district.split(",") if item in DISTRICTS]
    initial_sort = str(params.get("sort", "newest"))
    has_low = bool(str(params.get("low", "")))
    has_high = bool(str(params.get("high", "")))
    active_low = initial_low if has_low else None
    active_high = initial_high if has_high else None
    thousand_default = str(params.get("k", "")) == "1"
    order_map = {"newest": "-created_at", "low": "price", "high": "-price", "nearest": "-created_at"}
    search_version = int(st.session_state.get("listing_search_version", 0))
    user_id = (st.session_state.get("user") or {}).get("id")
    remote_cache_key = (
        cat, sub, initial_q, initial_district, active_low, active_high,
        initial_sort, user_id, search_version,
    )
    remote_rows = cached_remote_listings(
        remote_cache_key,
        category=cat, sub=sub, q=initial_q, district=initial_district,
        low=active_low,
        high=active_high,
        ordering=order_map.get(initial_sort, "-created_at"),
    )
    result_count = len(remote_rows) if remote_rows is not None else len(
        matches(cat, sub, initial_q, initial_district, active_low, active_high)
    )

    track_sig = (
        f"{cat}|{sub}|{initial_q}|{initial_district}|{initial_low}|"
        f"{initial_high}|{initial_sort}"
    )
    if st.session_state.get("track_filter_sig") != track_sig:
        st.session_state["track_filter_sig"] = track_sig
        if initial_q:
            ui_tracking.track(
                "search" if not (cat or sub) else "filter_change",
                "search" if not (cat or sub) else "list",
                data={"keyword_length": len(initial_q), "result_count": result_count},
            )
        if initial_district or has_low or has_high or initial_sort != "newest":
            ui_tracking.track(
                "filter_change", "list",
                data={
                    "district": initial_district,
                    "low": initial_low if has_low else None,
                    "high": initial_high if has_high else None,
                    "sort": initial_sort,
                    "result_count": result_count,
                },
            )
    page_head(
        heading or t("search"),
        eyebrow=alt_name(sub) if sub else (alt_name(cat) if cat else t("search_hint")),
        badge=t("results", count=result_count),
    )

    left, right = st.columns([1, 2.9], gap="large")
    with left:
        with st.container(border=True, key="filter-box"):
            st.markdown(f"<p class='eyebrow'>{html.escape(t('filters'))}</p>", unsafe_allow_html=True)
            thousand_key = f"f_k_{cat}_{sub}"
            thousand_state = bool(st.session_state.get(thousand_key, thousand_default))
            multiplier = 1000 if thousand_state else 1
            low_seed = initial_low // multiplier if has_low else 0
            high_seed = initial_high // multiplier if has_high else max_units
            low_seed = max(
                PRICE_SLIDER_MIN,
                min(max_units, int(round(low_seed / PRICE_SLIDER_STEP)) * PRICE_SLIDER_STEP),
            )
            high_seed = max(
                PRICE_SLIDER_MIN,
                min(max_units, int(round(high_seed / PRICE_SLIDER_STEP)) * PRICE_SLIDER_STEP),
            )
            if high_seed < low_seed:
                high_seed = low_seed
            query = st.text_input(
                t("keyword"), value=initial_q, max_chars=100,
                key=f"f_q_{cat}_{sub}"
            )
            low, high = st.slider(
                t("price_range"),
                PRICE_SLIDER_MIN,
                max_units,
                (low_seed, high_seed),
                step=PRICE_SLIDER_STEP,
                format="%dk" if thousand_state else "%d",
                key=f"f_price_{cat}_{sub}",
            )
            thousand = st.checkbox(
                t("thousand"),
                value=thousand_default,
                key=thousand_key,
                help=t("thousand_hint"),
            )
            if thousand:
                st.caption(
                    f"{t('thousand_hint')} · NT${low * 1000:,} – "
                    f"NT${high * 1000:,}"
                )
            districts = st.multiselect(
                t("tag_filter"),
                DISTRICTS,
                default=initial_districts,
                key=f"f_tags_{cat}_{sub}",
            )
            submitted = st.button(
                t("search"), key="filter_submit", type="primary", width="stretch"
            )
            if submitted:
                st.session_state["list_limit"] = 20
                st.session_state["listing_search_version"] = search_version + 1
                actual_multiplier = 1000 if thousand else 1
                low_value = int(low * actual_multiplier)
                high_value = int(high * actual_multiplier)
                route(
                    page="list",
                    category=cat or "",
                    sub=sub or "",
                    q=query.strip()[:100],
                    low=str(low_value) if low_value > 1 else "",
                    high=str(high_value),
                    district=",".join(districts),
                    sort=initial_sort,
                    k="1" if thousand else "",
                )
            if st.button(t("clear"), key="clear_filters", type="tertiary", width="stretch"):
                st.session_state["list_limit"] = 20
                st.session_state["listing_search_version"] = search_version + 1
                route(page="list", category=cat or "", sub=sub or "")

    rows = remote_rows if remote_rows is not None else matches(
        cat, sub, initial_q, initial_district, active_low, active_high
    )

    with right:
        top = st.columns([2, 1.15], gap="small", vertical_alignment="bottom")
        with top[0]:
            st.markdown(
                f"<p class='section-meta'>{html.escape(t('results', count=len(rows)))}</p>",
                unsafe_allow_html=True,
            )
        with top[1]:
            sort_labels = [t("newest"), t("price_low"), t("price_high"), t("nearest")]
            sort_keys = ["newest", "low", "high", "nearest"]
            order = st.selectbox(
                t("sort"),
                sort_labels,
                index=sort_keys.index(initial_sort) if initial_sort in sort_keys else 0,
                label_visibility="collapsed",
                key=f"sort_pick_{cat}_{sub}",
            )
        if order == t("price_low"):
            rows.sort(key=lambda row: row["price"] is None or row["price"])
        elif order == t("price_high"):
            rows.sort(key=lambda row: -(row["price"] or -1))
        else:
            rows.sort(key=lambda row: row["created"], reverse=True)

        signature = f"{cat}|{sub}|{initial_q}|{initial_district}|{initial_low}|{initial_high}"
        if st.session_state.get("list_sig") != signature:
            st.session_state["list_sig"] = signature
            st.session_state["list_limit"] = 20
        limit = st.session_state.setdefault("list_limit", 20)

        if not rows:
            # 保留目前分類／子分類頁面，先顯示原本的查無貼文提示
            empty_state(t("no_results"), "⌕")
            st.caption(t("search_advice"))

            if st.button(t("clear"), key="clear_empty", type="secondary"):
                st.session_state["list_limit"] = 20
                route(page="list", category=cat or "", sub=sub or "")

            # 目前分類沒有貼文時，在下方顯示全站熱門貼文
            section_head(t("hot_listings"), "🔥")
            hot_remote = remote_listings(ordering="-views") if api_enabled() else None
            hot_rows = hot_remote[:3] if hot_remote is not None else sorted(
                all_listings(),
                key=lambda item: item.get("views", 0),
                reverse=True,
            )[:3]

            if hot_rows:
                for hot_row in hot_rows:
                    card(hot_row, ns=f"hot_empty_{cat or 'all'}_{sub or 'all'}")
            else:
                empty_state(t("no_results"), "🔥")

            return

        for row in rows[:limit]:
            card(row, ns="list")
        if len(rows) > limit:
            if st.button(t("load_more"), key="load_more", type="secondary", width="stretch"):
                st.session_state["list_limit"] = limit + 20
                st.rerun()

def card(row, ns="list"):
    if row.get("is_favorited"):
        st.session_state["favorites"].add(row["id"])
    stat = t(row["status"]) if row["status"] in {"active", "draft", "sold", "expired"} else row["status"]
    icon = cat_icon(row["category"])
    snippet = row["description"][:96] + ("…" if len(row["description"]) > 96 else "")
    with st.container(border=True, key=f"listing_{ns}_{row['id']}"):
        thumb, body, side = st.columns([0.75, 4.2, 1.55], gap="medium", vertical_alignment="center")
        with thumb:
            cover_image = row.get("cover_image")
            if cover_image:
                st.markdown(
                    f"<div class='thumb'><img class='thumb-image' "
                    f"src='{html.escape(str(cover_image), quote=True)}' "
                    f"alt='{html.escape(str(row['title']), quote=True)}'></div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(f"<div class='thumb'>{html.escape(icon)}</div>", unsafe_allow_html=True)
        with body:
            st.markdown(
                f"<div class='card-topline'>"
                f"<span class='badge badge-{status_class(row['status'])}'>{html.escape(str(stat))}</span>"
                f"<span class='views-pill'>{html.escape(t('views_label'))} <strong>{row['views']}</strong></span>"
                f"</div>"
                f"<div class='listing-title'>{html.escape(row['title'])}</div>"
                f"<p class='meta'>{html.escape(row['district'])} · {html.escape(str(row['created']))}</p>"
                f"<p class='desc-snippet'>{html.escape(snippet)}</p>",
                unsafe_allow_html=True,
            )
        with side:
            st.markdown(
                f"<p class='price'>{html.escape(price(row['price']))}</p>",
                unsafe_allow_html=True,
            )
            if st.button(
                t("open_listing"),
                key=f"open_{ns}_{row['id']}",
                type="primary",
                width="stretch",
            ):
                route(page="listing", id=row["id"])
            favorite(row["id"], f"fav_{ns}_{row['id']}")

def detail(ident):
    remote = api_request("GET", f"listings/{ident}/") if api_enabled() else None
    row = api_listing(remote) if remote is not None else next(
        (item for item in all_listings() if item["id"] == ident), None
    )
    if not row or row["status"] in {"removed", "expired"}:
        st.warning(t("not_available"))
        if st.button(t("back_home"), key="detail_back", type="secondary"):
            route(page="home")
        return
    icon = cat_icon(row["category"])
    crumbs(
        (t("home"), {"page": "home"}),
        (cname(row["category"]), {"page": "category", "category": row["category"]}),
        (
            cname(row["sub"]),
            {"page": "list", "category": row["category"], "sub": row["sub"]},
        ),
    )
    page_head(
        row["title"],
        eyebrow=f"{cname(row['category'])} / {cname(row['sub'])}",
        subtitle=alt_name(row["sub"]),
    )

    main, aside = st.columns([2.2, 1], gap="large")
    with main:
        cover_image = row.get("cover_image")
        hero_media = (
            f"<img class='detail-image' src='{html.escape(str(cover_image), quote=True)}' "
            f"alt='{html.escape(str(row['title']), quote=True)}'>"
            if cover_image else f"<span>{html.escape(icon)}</span>"
        )
        st.markdown(
            f"<div class='detail-hero'>{hero_media}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='meta-row'><span>{html.escape(t('location'))}: {html.escape(row['district'])}</span>"
            f"<span>{html.escape(t('published'))}: {html.escape(str(row['created']))}</span>"
            f"<span>{html.escape(t('views'))}: {row['views']}</span></div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"<h2 class='block-title'>{html.escape(t('description'))}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p class='body-text'>{html.escape(row['description'])}</p>", unsafe_allow_html=True)

        if st.session_state.get("contact") == row["id"]:
            with st.container(border=True, key="contact-panel"):
                with st.form("contact_form", border=False):
                    message = st.text_area(
                        t("contact"), placeholder=t("message_hint"), max_chars=1000
                    )
                    if st.form_submit_button(t("send"), type="primary"):
                        if not action_guard(f"send_message:{row['id']}"):
                            st.info(t("processing") if "processing" in TEXT.get(st.session_state["lang"], {}) else "請求處理中，請勿重複送出。")
                        elif message.strip():
                            result = api_request("POST", "messages/", payload={
                                "listing_id": row["id"], "body": message.strip(),
                            }) if api_enabled() else {}
                            if result is not None:
                                st.success(t("message_sent"))
                                ui_tracking.track(
                                    "message", "listing", target_id=row["id"],
                                    data={"listing_id": str(row["id"])},
                                )
                                st.session_state.pop("contact")
                            else:
                                st.error(t("form_error"))
                        else:
                            st.error(t("form_error"))
        if st.session_state.get("report") == row["id"]:
            with st.container(border=True, key="report-panel"):
                with st.form("report_form", border=False):
                    reason_label = st.selectbox(
                        t("report_reason"),
                        [
                            t("report_scam"),
                            t("report_spam"),
                            t("report_inappropriate"),
                            t("report_category"),
                            t("report_other"),
                        ],
                    )
                    note = st.text_area(t("report_note"), max_chars=500)
                    if st.form_submit_button(t("send"), type="primary"):
                        if not action_guard(f"report:{row['id']}"):
                            st.info("請求處理中，請勿重複送出。")
                        else:
                            reason_map = {
                                t("report_scam"): "scam", t("report_spam"): "spam",
                                t("report_inappropriate"): "inappropriate",
                                t("report_category"): "category", t("report_other"): "other",
                            }
                            result = api_request("POST", f"listings/{row['id']}/report/", payload={
                                "reason": reason_map[reason_label], "note": note.strip(),
                            }) if api_enabled() else {}
                            if result is not None:
                                st.success(t("report_sent"))
                                ui_tracking.track(
                                    "report", "listing", target_id=row["id"],
                                    data={"listing_id": str(row["id"]), "reason": reason_map[reason_label]},
                                )
                                st.session_state.pop("report")
                            else:
                                st.error(t("form_error"))

    with aside:
        with st.container(border=True, key="detail-side"):
            st.markdown(
                f"<p class='price-lg'>{html.escape(price(row['price']))}</p>"
                f"<span class='badge badge-{status_class(row['status'])}'>{html.escape(str(t(row['status'])))}</span>",
                unsafe_allow_html=True,
            )
            st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
            favorite(row["id"], "detail_fav")
            if st.button(t("contact"), key="contact_btn", type="primary", width="stretch"):
                if require_login("contact", row["id"]):
                    st.session_state["contact"] = row["id"]
            copy_link_button(st.context.url)
            if st.button(t("report"), key="report_btn", width="stretch"):
                if require_login("report", row["id"]):
                    st.session_state["report"] = row["id"]
            st.markdown("<div class='divider'></div>", unsafe_allow_html=True)
            initials = (row["seller"] or "CL")[:2].upper()
            st.markdown(
                f"<p class='eyebrow'>{html.escape(t('seller_info'))}</p>"
                f"<div class='seller-row'><span class='avatar'>{html.escape(initials)}</span>"
                f"<div><p class='seller-name'>{html.escape(row['seller'])}</p>"
                f"<p class='meta'>{html.escape(t('member_since'))}: 2025</p></div></div>",
                unsafe_allow_html=True,
            )

def login():
    # 測試模式：不顯示帳密欄位，直接建立測試使用者
    if now_use == "test":
        if not st.session_state.get("user") or st.session_state["user"].get("mode") != "test":
            st.session_state["user"] = {
                "id": "test-user",
                "email": "test@example.local",
                "name": "測試使用者",
                "mode": "test",
            }
            st.session_state["access_token"] = None
            st.session_state["refresh_token"] = None

        pending = st.session_state.pop("pending", None)
        if pending:
            action, target = pending
            if action in {"contact", "report"}:
                st.session_state[action] = target
            elif action == "favorite":
                st.session_state["favorites"].add(target)
                route(page="listing", id=target)
            elif action == "post":
                route(page="post")
            elif action == "me":
                route(page="me")

        route(page="home")

    # root 模式：保留給未來 Plugin 使用
    if now_use == "root":
        st.info("Root 模式尚未開放，之後再加入外掛登入與權限管理。")
        return

    # 一般使用者模式：使用 Django API 驗證帳號密碼
    left, middle, right = st.columns([1, 1.35, 1], gap="large")
    with middle:
        st.markdown(
            f"<div class='auth-brand'><div class='auth-mark'>CL</div>"
            f"<h1>{html.escape(t('login'))}</h1>"
            f"<p>{html.escape(t('login_subtitle'))}</p></div>",
            unsafe_allow_html=True,
        )

        with st.container(border=True, key="auth-box"):
            with st.form("login_form", border=False):
                email = st.text_input(t("email"), max_chars=254)
                password = st.text_input(
                    t("password"),
                    type="password",
                    max_chars=128,
                    help=t("password_rule"),
                )
                submitted = st.form_submit_button(
                    t("login"), type="primary", width="stretch"
                )

            if submitted:
                if not action_guard("login_submit"):
                    st.info("請求處理中，請勿重複送出。")
                    return
                if not email.strip() or not password:
                    st.error("請輸入 Email 與密碼。")
                    return
                if not api_enabled():
                    st.error("服務尚未連線，無法驗證帳號密碼。")
                    return

                result = api_request("POST", "auth/login/", payload={
                    "email": email.strip(),
                    "password": password,
                })
                if not isinstance(result, dict):
                    st.error(t("invalid_login"))
                    return

                user = result.get("user") or {}
                access = result.get("access")
                if not isinstance(user, dict) or not access:
                    st.error(t("invalid_login"))
                    return

                st.session_state["access_token"] = access
                st.session_state["refresh_token"] = result.get("refresh")
                st.session_state["user"] = {
                    "id": user.get("id"),
                    "email": user.get("email") or email.strip(),
                    "name": user.get("display_name") or email.split("@")[0],
                    "mode": "user",
                }
                st.success(t("login_success"))

                pending = st.session_state.pop("pending", None)
                if pending:
                    action, target = pending
                    if action == "favorite":
                        result = api_request("POST", f"listings/{target}/favorite/")
                        if result is None:
                            st.error(t("form_error"))
                            return
                        st.session_state["favorites"].add(target)
                        route(page="listing", id=target)
                    elif action in {"contact", "report"}:
                        st.session_state[action] = target
                        route(page="listing", id=target)
                    elif action == "post":
                        route(page="post")
                    elif action == "me":
                        route(page="me")

                route(page="home")

            st.markdown(
                f"<p class='auth-switch'>{html.escape(t('no_account'))}</p>",
                unsafe_allow_html=True,
            )
            if st.button(t("register"), key="go_register", type="tertiary", width="stretch"):
                route(page="register")

def register():
    left, middle, right = st.columns([1, 1.35, 1], gap="large")
    with middle:
        st.markdown(
            f"<div class='auth-brand'><div class='auth-mark'>CL</div>"
            f"<h1>{html.escape(t('register'))}</h1>"
            f"<p>{html.escape(t('register_subtitle'))}</p></div>",
            unsafe_allow_html=True,
        )
        with st.container(border=True, key="auth-box"):
            with st.form("register_form", border=False):
                name = st.text_input(t("display_name"), max_chars=60)
                email = st.text_input(t("email"), max_chars=254)
                password = st.text_input(
                    t("password"),
                    type="password",
                    max_chars=128,
                    help=t("password_rule"),
                )
                confirm = st.text_input(
                    t("confirm_password"), type="password", max_chars=128
                )
                terms = st.checkbox(t("agree_terms"))
                submitted = st.form_submit_button(
                    t("register"), type="primary", width="stretch"
                )
            if submitted:
                if not action_guard("register_submit"):
                    st.info("請求處理中，請勿重複送出。")
                    return
                secure = (
                    len(password) >= 8
                    and bool(re.search(r"[A-Za-z]", password))
                    and bool(re.search(r"\d", password))
                )
                has_error = False

                if not name.strip():
                    st.error(f"{t('display_name')}: {t('form_error')}")
                    has_error = True
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                    st.error(f"{t('email')}: {t('form_error')}")
                    has_error = True
                if not secure:
                    st.error(f"{t('password')}: {t('password_rule')}")
                    has_error = True
                elif password != confirm:
                    st.error(f"{t('confirm_password')}: {t('password_mismatch')}")
                    has_error = True
                if not terms:
                    st.error(f"{t('agree_terms')}: {t('form_error')}")
                    has_error = True
                    
                if not has_error:
                    if api_enabled():
                        result = api_request("POST", "auth/register/", payload={
                            "display_name": name.strip(), "email": email.strip(), "password": password,
                        })
                        if result is None:
                            st.error(registration_error_message(
                                st.session_state.get("api_error")
                            ))
                            return
                    st.success(t("register_success"))
                    route(page="login")
                
            st.markdown(
                f"<p class='auth-switch'>{html.escape(t('have_account'))}</p>",
                unsafe_allow_html=True,
            )
            if st.button(t("login"), key="go_login", type="tertiary", width="stretch"):
                route(page="login")

def post_page():
    if not require_login("post", ""):
        return
    page_head(t("new_listing"), eyebrow=t("post"), subtitle=t("latest"))
    main, aside = st.columns([2.15, 1], gap="large")
    with main:
        with st.container(border=True, key="post-form-box"):
            parents = [item[0] for item in MAIN_CATEGORIES]
            select_cols = st.columns(2, gap="medium")
            with select_cols[0]:
                cat = st.selectbox(t("category"), parents, format_func=cname, key="post_cat")
            with select_cols[1]:
                sub = st.selectbox(
                    t("subcategory"),
                    [item["slug"] for item in subs(cat)],
                    format_func=cname,
                    key=f"post_sub_{cat}",
                )
            with st.form("post_form", border=False):
                title = st.text_input(
                    t("title"), max_chars=80, placeholder=t("title_hint")
                )
                desc = st.text_area(
                    t("description"),
                    max_chars=400,
                    placeholder=t("description_hint"),
                )
                money = st.columns(2, gap="medium")
                with money[0]:
                    amount = st.number_input(t("price"), 0, 9_999_999, 0)
                with money[1]:
                    negotiable = st.checkbox(t("negotiable_check"))
                district = st.selectbox(t("district"), DISTRICTS)
                files = st.file_uploader(
                    t("images"),
                    type=["jpg", "jpeg", "png", "webp"],
                    accept_multiple_files=False,
                    help=t("image_upload_hint"),
                )
                contact_method = st.radio(
                    t("contact_method"),
                    [t("internal_message"), t("show_email")],
                )
                terms = st.checkbox(t("agree_terms"))
                buttons = st.columns(2, gap="medium")
                with buttons[0]:
                    draft = st.form_submit_button(t("save_draft"), width="stretch")
                with buttons[1]:
                    publish = st.form_submit_button(
                        t("publish"), type="primary", width="stretch"
                    )
            if draft or publish:
                action_name = "publish_listing" if publish else "save_draft_listing"
                if not action_guard(action_name):
                    st.info("請求處理中，請勿重複送出。")
                    return
                has_error = False
                
                if not (4 <= len(title.strip()) <= 80):
                    st.error(f"{t('title')}: {t('title_hint')}")
                    has_error = True
                    
                if not (2 <= len(desc.strip()) <= 400):
                    st.error(f"{t('description')}: {t('description_hint')}")
                    has_error = True
                    
                too_big = files is not None and files.size > 5 * 1024 * 1024
                if too_big:
                    st.error(t("image_error"))
                    has_error = True
                    
                if not terms:
                    st.error(f"{t('agree_terms')}: {t('form_error')}")
                    has_error = True

                if not has_error:
                    record = {
                        "id": str(
                            2000
                            + len(st.session_state["created"])
                            + len(st.session_state["drafts"])
                        ),
                        "category": cat,
                        "sub": sub,
                        "title": title.strip(),
                        "description": desc.strip(),
                        "price": None if negotiable else int(amount),
                        "district": district,
                        "created": str(date.today()),
                        "status": "active" if publish else "draft",
                        "seller": st.session_state["user"]["name"],
                        "views": 0,
                    }
                    if files and not api_enabled():
                        image_type = files.type or "image/jpeg"
                        encoded_image = base64.b64encode(files.getvalue()).decode("ascii")
                        record["cover_image"] = f"data:{image_type};base64,{encoded_image}"
                    if api_enabled():
                        payload = {
                            "category": cat, "sub": sub, "title": title.strip(),
                            "description": desc.strip(),
                            "negotiable": str(negotiable).lower(), "district": district,
                            "status": "active" if publish else "draft",
                            "contact_method": "message" if contact_method == t("internal_message") else "email",
                            "show_email": str(contact_method == t("show_email")).lower(),
                        }
                        if not negotiable:
                            payload["price"] = str(int(amount))
                        upload = None
                        if files:
                            upload = {
                                "cover_image": (
                                    files.name, files.getvalue(), files.type or "application/octet-stream"
                                )
                            }
                        result = api_request("POST", "listings/", payload=payload, files=upload)
                        if result is None:
                            st.error(t("form_error"))
                            return
                        record = api_listing(result)
                        if publish:
                            ui_tracking.track(
                                "post_listing", "post", target_id=record["id"],
                                data={"category": cat, "sub": sub, "status": "active"},
                            )
                            st.success(t("published_success"))
                            route(page="listing", id=record["id"])
                        st.success(t("draft_success"))
                    elif publish:
                        st.session_state["created"].append(record)
                        ui_tracking.track(
                            "post_listing", "post", target_id=record["id"],
                            data={"category": cat, "sub": sub, "status": "active"},
                        )
                        st.success(t("published_success"))
                        route(page="listing", id=record["id"])
                    else:
                        st.session_state["drafts"].append(record)
                        st.success(t("draft_success"))

    with aside:
        with st.container(border=True, key="post-tips"):
            st.markdown(
                f"<p class='eyebrow'>{html.escape(t('post_tips'))}</p>"
                f"<h3>{html.escape(t('checklist'))}</h3>"
                f"<ul class='tips'>"
                f"<li>{html.escape(t('title_hint'))}</li>"
                f"<li>{html.escape(t('description_hint'))}</li>"
                f"<li>{html.escape(t('image_error'))}</li>"
                f"</ul>",
                unsafe_allow_html=True,
            )


def profile():
    if not require_login("me", ""):
        return
    user = st.session_state["user"]
    initials = (user["name"] or "CL")[:2].upper()
    page_head(t("profile"), eyebrow=t("account"), subtitle=user["email"])
    with st.container(border=True, key="profile-card"):
        head = st.columns([0.6, 3.6, 1.2], gap="medium", vertical_alignment="center")
        with head[0]:
            st.markdown(
                f"<span class='avatar avatar-lg'>{html.escape(initials)}</span>",
                unsafe_allow_html=True,
            )
        with head[1]:
            st.markdown(
                f"<p class='seller-name'>{html.escape(user['name'])}</p>"
                f"<p class='meta'>{html.escape(user['email'])}</p>",
                unsafe_allow_html=True,
            )
        with head[2]:
            if st.button(t("logout"), key="logout_top", type="secondary", width="stretch"):
                if api_enabled():
                    api_request("POST", "auth/logout/", payload={
                        "refresh": st.session_state.get("refresh_token") or "",
                    })
                st.session_state["user"] = None
                st.session_state["access_token"] = None
                st.session_state["refresh_token"] = None
                route(page="home")

    section_keys = ["favorites", "my_listings", "messages", "notifications", "history", "feedback", "settings", ]
    section = st.radio(
        t("account"), section_keys, format_func=t, horizontal=True,
        label_visibility="collapsed", key="profile_section",
    )
    if section == "favorites":
        remote = api_request("GET", "favorites/") if api_enabled() else None
        rows = [api_listing(row) for row in api_items(remote)] if remote is not None else [
            row for row in all_listings() if row["id"] in st.session_state["favorites"]
        ]
        if rows:
            for row in rows: card(row, ns="fav")
        else: empty_state(t("empty_favorites"), "♡")
    elif section == "my_listings":
        remote = api_request("GET", "my-listings/") if api_enabled() else None
        rows = [api_listing(row) for row in api_items(remote)] if remote is not None else st.session_state["created"] + st.session_state["drafts"]
        if rows:
            for row in rows:
                col1, col2 = st.columns([4, 1])
                with col1: card(row, ns="mine")
                with col2:
                    if st.button(t("edit"), key=f"edit_{row['id']}", width="stretch"):
                        st.session_state["edit_target"] = row; route(page="edit")
                    if st.button(t("delete"), key=f"del_{row['id']}", type="secondary", width="stretch"):
                        if not action_guard(f"delete_listing:{row['id']}"):
                            st.warning("請求處理中，請勿重複點擊。")
                        else:
                            result = api_request("DELETE", f"listings/{row['id']}/") if api_enabled() else {}
                            if result is not None:
                                if row in st.session_state["created"]: st.session_state["created"].remove(row)
                                if row in st.session_state["drafts"]: st.session_state["drafts"].remove(row)
                                st.rerun()
                            else: st.error(t("form_error"))
        else: empty_state(t("empty_listings"), "▤")
    elif section == "messages":
        remote = api_request("GET", "messages/") if api_enabled() else None
        messages = api_items(remote) if remote is not None else []
        if messages:
            for message in messages:
                st.write(message.get("body", "")); st.caption(message.get("created_at", ""))
        else: empty_state(t("empty_messages"), "✉")
    elif section == "notifications":
        remote = api_request("GET", "notifications/") if api_enabled() else None
        notices = api_items(remote) if remote is not None else []
        if notices:
            for notice in notices:
                st.write(notice.get("title", "")); st.caption(notice.get("body", ""))
        else: empty_state(t("empty_notifications"), "◔")
    elif section == "feedback":
        page_head(
            t("feedback"),
            eyebrow=t("account"),
            subtitle=t("feedback_content")
        )

        with st.container(border=True):
            with st.form("feedback_form"):
                feedback_name = st.text_input("姓名（可使用暱稱）", max_chars=60)
                student_id = st.text_input("學號", max_chars=20)
                group_number = st.number_input("組別（第幾組）", min_value=1, max_value=99, value=1, step=1)

                feedback_type = st.selectbox(
                    t("feedback_type"),
                    [
                        t("feedback_suggestion"),
                        t("feedback_bug"),
                        t("feedback_experience"),
                        t("feedback_other")
                    ]
                )

                rating = st.slider(
                    t("feedback_rating"),
                    min_value=1,
                    max_value=10,
                    value=10
                )

                content = st.text_area(
                    t("feedback_content"),
                    placeholder=t("feedback_hint"),
                    max_chars=1000
                )

                submitted = st.form_submit_button(
                    t("feedback_submit"),
                    type="primary",
                    width="stretch"
                )

                if submitted:
                    if not action_guard("submit_feedback"):
                        st.info("請求處理中，請勿重複送出。")
                    elif not feedback_name.strip() or not student_id.strip() or not content.strip():
                        st.error("請填寫姓名、學號與意見內容。")
                    else:
                        type_map = {
                            t("feedback_suggestion"): "suggestion",
                            t("feedback_bug"): "bug",
                            t("feedback_experience"): "experience",
                            t("feedback_other"): "other"
                        }
                        feedback_record = {
                            "name": feedback_name.strip(),
                            "student_id": student_id.strip(),
                            "group_number": int(group_number),
                            "feedback_type": type_map[feedback_type],
                            "rating": rating,
                            "content": content.strip(),
                        }

                        # 測試模式：儲存在本次 Streamlit Session，不需寫入後端
                        if user.get("mode") == "test":
                            st.session_state["test_feedback"].append(feedback_record)
                            st.success(t("feedback_success"))
                            st.rerun()
                        elif not api_enabled():
                            st.error("後端 API 尚未連線。")
                        else:
                            result = api_request(
                                "POST",
                                "feedback/",
                                payload=feedback_record
                            )
                            if result is not None:
                                st.success(t("feedback_success"))
                                st.rerun()
                            else:
                                detail = st.session_state.get("api_error")
                                if isinstance(detail, dict):
                                    detail = "; ".join(
                                        f"{k}: {v}" if k != "detail" else str(v)
                                        for k, v in detail.items()
                                    ) or None
                                if detail:
                                    st.error(f"{t('form_error')}（API: {detail}）")
                                else:
                                    st.error(t("form_error"))

        # 顯示回饋紀錄：測試模式顯示本次 Session 的測試資料；一般模式讀取後端。
        if user.get("mode") == "test":
            rows = st.session_state.get("test_feedback", [])
        else:
            remote = api_request("GET", "feedback/") if api_enabled() else None
            rows = api_items(remote) if remote is not None else []

        if rows:
            for item in rows:
                with st.container(border=True):
                    st.write(item.get("content", ""))
                    st.caption(f"姓名：{item.get('name', '')}｜學號：{item.get('student_id', '')}｜第 {item.get('group_number', '')} 組")
                    st.caption(f"評分：{item.get('rating', '')} / 10")
                    st.caption(f"狀態：{item.get('status', '測試資料' if user.get('mode') == 'test' else 'pending')}")
        else:
            empty_state(t("feedback_empty"), "✉")
    elif section == "history":
        remote = api_request("GET", "history/") if api_enabled() else None
        history = api_items(remote) if remote is not None else []
        if history:
            for entry in history: card(api_listing(entry["listing"]), ns="history")
        else: empty_state(t("empty_history"), "🕒")
    else:
        remote = api_request("GET", "settings/") if api_enabled() else {}
        remote = remote or {}
        with st.container(border=True, key="settings-box"):
            with st.form("settings_form", border=False):
                display_name = st.text_input(t("display_name"), value=remote.get("display_name", user["name"]))
                email_notifications = st.checkbox(t("email_notification"), value=remote.get("email_notifications", True))
                if st.form_submit_button(t("save_preferences"), type="primary"):
                    if not action_guard("save_preferences"):
                        st.info("請求處理中，請勿重複送出。")
                    else:
                        result = api_request("PATCH", "settings/", payload={
                            "display_name": display_name.strip(), "email_notifications": email_notifications,
                        }) if api_enabled() else {}
                        if result is not None:
                            st.session_state["user"]["name"] = display_name.strip() or user["name"]
                            st.success(t("settings_saved"))
                        else: st.error(t("form_error"))

def edit_page():
    if not require_login("me", ""):
        return
    row = st.session_state.get("edit_target")
    if not row:
        route(page="me")
        return

    page_head(t("edit"), eyebrow=t("edit"), subtitle=t("my_listings"))
    with st.container(border=True, key="edit-form-box"):
        current_cover = row.get("cover_image")
        if current_cover:
            st.markdown(
                f"<p class='eyebrow'>{html.escape(t('current_cover_image'))}</p>"
                f"<img class='edit-cover-image' src='{html.escape(str(current_cover), quote=True)}' "
                f"alt='{html.escape(str(row['title']), quote=True)}'>",
                unsafe_allow_html=True,
            )
        with st.form("edit_form", border=False):
            title = st.text_input(t("title"), value=row["title"], max_chars=80)
            desc = st.text_area(t("description"), value=row["description"], max_chars=400)
            amount = st.number_input(t("price"), 0, 9_999_999, int(row["price"] or 0))
            negotiable = st.checkbox(t("negotiable_check"), value=row["price"] is None)
            replacement_image = st.file_uploader(
                t("replace_cover_image"),
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=False,
                key=f"edit_cover_{row['id']}",
                help=t("image_upload_hint"),
            )
            remove_image = st.checkbox(
                t("remove_cover_image"),
                value=False,
                disabled=not bool(current_cover) or replacement_image is not None,
                key=f"remove_cover_{row['id']}",
            )
            
            # 送出更新
            if st.form_submit_button(t("save"), type="primary", width="stretch"):
                if not action_guard(f"edit_listing:{row['id']}"):
                    st.info("請求處理中，請勿重複送出。")
                    return
                has_error = False
                if not (4 <= len(title.strip()) <= 80):
                    st.error(f"{t('title')}: {t('title_hint')}")
                    has_error = True
                if not (2 <= len(desc.strip()) <= 400):
                    st.error(f"{t('description')}: {t('description_hint')}")
                    has_error = True
                if replacement_image and replacement_image.size > 5 * 1024 * 1024:
                    st.error(t("image_error"))
                    has_error = True
                
                if not has_error:
                    payload = {
                        "title": title.strip(), "description": desc.strip(),
                        "price": None if negotiable else int(amount),
                        "negotiable": negotiable,
                    }
                    upload = None
                    if replacement_image:
                        upload = {
                            "cover_image": (
                                replacement_image.name,
                                replacement_image.getvalue(),
                                replacement_image.type or "application/octet-stream",
                            )
                        }
                    elif remove_image:
                        payload["remove_cover_image"] = True
                    result = api_request(
                        "PATCH", f"listings/{row['id']}/", payload=payload, files=upload
                    ) if api_enabled() else {}
                    if result is None:
                        st.error(t("form_error"))
                        return
                    if api_enabled():
                        row.update(api_listing(result))
                    else:
                        row.update(payload)
                        if replacement_image:
                            image_type = replacement_image.type or "image/jpeg"
                            encoded_image = base64.b64encode(replacement_image.getvalue()).decode("ascii")
                            row["cover_image"] = f"data:{image_type};base64,{encoded_image}"
                        elif remove_image:
                            row["cover_image"] = None
                    del st.session_state["edit_target"]
                    st.success(t("settings_saved"))
                    route(page="me")

def utility_bar():
    """Small nav row for the Week 10/11 pages."""
    with st.container(horizontal=True, key="utility-bar", gap="small"):
        visible_pages = [t("feedback_page")]
        if can_view_analytics():
            visible_pages.append(t("analytics"))
        st.markdown(
            f"<span class='section-meta'>{html.escape(' · '.join(visible_pages))}</span>",
            unsafe_allow_html=True,
        )
        if st.button(f"✍ {t('feedback_page')}", key="nav_feedback", type="tertiary"):
            route(page="feedback")
        if can_view_analytics():
            if st.button(f"📊 {t('analytics')}", key="nav_analytics", type="tertiary"):
                route(page="analytics")


def feedback_page():
    page_head(
        t("feedback_page"),
        eyebrow=t("feedback"),
        subtitle=t("feedback_page_sub"),
    )
    page_options = {
        "home": "首頁 Home",
        "category": "分類頁 Category",
        "list": "列表頁 List",
        "listing": "貼文詳情 Listing",
        "search": "搜尋結果 Search",
        "post": "刊登頁 Post",
        "me": "個人中心 Profile",
    }
    labels = list(page_options.values())
    default_about = {"home": 0, "category": 1, "list": 2, "listing": 3, "search": 4, "post": 5, "me": 6}
    about_now = str(st.query_params.get("about", ""))
    with st.container(border=True, key="page-feedback-box"):
        with st.form("page_feedback_form", border=False):
            about_label = st.selectbox(
                t("page_rated"), labels, index=default_about.get(about_now, 0)
            )
            rating_label = st.radio(
                t("feedback_rating"), [t("like"), t("dislike")], horizontal=True
            )
            comment = st.text_area(
                t("feedback_content"), placeholder=t("feedback_hint"), max_chars=2000
            )
            person = st.text_input(t("your_name"), max_chars=60)
            group = st.number_input(t("group_optional"), 1, 99, 1)
            submitted = st.form_submit_button(
                t("feedback_submit"), type="primary", width="stretch"
            )
        if submitted:
            if not action_guard("page_feedback_submit"):
                st.info("請求處理中，請勿重複送出。")
            elif not comment.strip():
                st.error(t("feedback_required"))
            elif not api_enabled():
                st.error("後端 API 尚未連線。")
            else:
                page_id = next(
                    key for key, label in page_options.items() if label == about_label
                )
                rating = "like" if rating_label == t("like") else "dislike"
                result = api_request("POST", "page-feedback/", payload={
                    "page_id": page_id,
                    "rating": rating,
                    "comment": comment.strip(),
                    "session_id": ui_tracking.session_id(),
                    "name": person.strip(),
                    "group_number": int(group),
                })
                if result is not None:
                    ui_tracking.track(
                        "page_feedback", page_id, target_id=page_id,
                        data={"rating": rating, "comment_length": len(comment.strip())},
                    )
                    st.success(t("feedback_thanks"))
                else:
                    st.error(t("form_error"))

    section_head(t("analytics_feedback_by_page"), t("feedback"))
    today = date.today()
    summary = api_request(
        "GET", "analytics/summary/",
        params={"from": (today - timedelta(days=29)).isoformat(), "to": today.isoformat()},
    ) if api_enabled() else None
    rows = (summary or {}).get("feedback_by_page") or []
    if rows:
        for row in rows:
            st.markdown(
                f"<div class='notice'><span class='badge'>{html.escape(str(row.get('page_id')))}</span>"
                f"<div><p class='desc-snippet'>👍 {row.get('like', 0)} · 👎 {row.get('dislike', 0)}</p></div></div>",
                unsafe_allow_html=True,
            )
    else:
        empty_state(t("analytics_no_data"), "✍")


def analytics_page():
    import pandas as pd

    if not can_view_analytics():
        st.info("使用統計僅限 test@gmail.com 帳號查看。" if st.session_state["lang"] == "zh-TW"
                else "Usage analytics is available only to the test@gmail.com account.")
        return

    page_head(t("analytics"), eyebrow=t("analytics"), subtitle=t("analytics_sub"))
    today = date.today()
    controls = st.columns([1, 1, 0.8], gap="small", vertical_alignment="bottom")
    with controls[0]:
        start = st.date_input(t("analytics_start"), value=today - timedelta(days=13), key="analytics_from")
    with controls[1]:
        end = st.date_input(t("analytics_end"), value=today, key="analytics_to")
    with controls[2]:
        if st.button(t("analytics_refresh"), key="analytics_refresh", type="primary", width="stretch"):
            st.rerun()

    if not api_enabled():
        st.warning(t("analytics_error"))
        return
    data = api_request(
        "GET", "analytics/summary/",
        params={"from": start.isoformat(), "to": end.isoformat()},
    )
    if not data:
        st.warning(t("analytics_error"))
        return

    totals = data.get("totals") or {}
    kpis = st.columns(6)
    for column, key, label in zip(
        kpis,
        ["events", "sessions", "page_views", "avg_visible_seconds", "likes", "dislikes"],
        ["analytics_events", "analytics_sessions", "analytics_views",
         "analytics_dwell", "analytics_likes", "analytics_dislikes"],
    ):
        with column:
            st.metric(t(label), totals.get(key, 0))

    if not totals.get("events") and not totals.get("feedback"):
        st.info(t("analytics_no_data"))
        return

    pages = data.get("pages") or []
    if pages:
        frame = pd.DataFrame(pages).set_index("page_id")
        section_head(t("analytics_by_page"))
        st.bar_chart(frame[["events"]])
        dwell = frame[frame["duration_samples"] > 0]["avg_visible_seconds"]
        if not dwell.empty:
            section_head(t("analytics_dwell_by_page"))
            st.bar_chart(dwell)

    by_type = data.get("events_by_type") or []
    if by_type:
        frame = pd.DataFrame(by_type).set_index("event_type")
        section_head(t("analytics_by_type"))
        st.bar_chart(frame[["count"]])

    feedback_rows = data.get("feedback_by_page") or []
    if feedback_rows:
        frame = pd.DataFrame(feedback_rows).set_index("page_id")[["like", "dislike"]]
        section_head(t("analytics_feedback_by_page"))
        st.bar_chart(frame)

    insights = []
    if pages:
        busiest = max(pages, key=lambda row: row.get("events", 0))
        insights.append(f"操作最多的頁面是 `{busiest['page_id']}`（{busiest['events']} 次）。")
        measured = [row for row in pages if row.get("duration_samples")]
        if measured:
            longest = max(measured, key=lambda row: row.get("avg_visible_seconds", 0))
            insights.append(
                f"平均停留最久的是 `{longest['page_id']}`"
                f"（{longest['avg_visible_seconds']} 秒，{longest['duration_samples']} 筆樣本）。"
            )
    if feedback_rows:
        disliked = [
            row for row in feedback_rows
            if row.get("dislike", 0) > row.get("like", 0)
        ]
        if disliked:
            worst = max(disliked, key=lambda row: row.get("dislike", 0))
            insights.append(
                f"`{worst['page_id']}` 的倒讚多於按讚（👍 {worst['like']} / 👎 {worst['dislike']}），"
                "建議優先檢查該頁的資訊清楚度與操作回饋。"
            )
    if insights:
        section_head(t("analytics_insight"))
        for line in insights:
            st.markdown(f"- {line}")


def not_found():
    st.markdown(
        f"<div class='empty' style='margin-top:2rem'>"
        f"<span class='empty-ico'>🧭</span>"
        f"<h3>{html.escape(t('not_found'))}</h3>"
        f"<p>{html.escape(t('search_advice'))}</p></div>",
        unsafe_allow_html=True,
    )
    if st.button(t("back_home"), key="not_found_home", type="primary"):
        route(page="home")


def main():
    init()
    style()
    ui_tracking.init_tracker()
    topbar()
    utility_bar()
    page = str(st.query_params.get("page", "home"))
    target = str(
        st.query_params.get("id")
        or st.query_params.get("sub")
        or st.query_params.get("category")
        or ""
    )
    ui_tracking.page_enter(page, target)
    if page == "home":
        home()
    elif page == "category":
        category_page(str(st.query_params.get("category", "")))
    elif page == "list":
        listing_list(
            str(st.query_params.get("category", "")) or None,
            str(st.query_params.get("sub", "")) or None,
            str(st.query_params.get("q", "")),
        )
    elif page == "listing":
        detail(str(st.query_params.get("id", "")))
    elif page == "search":
        listing_list(q=str(st.query_params.get("q", "")))
    elif page == "login":
        login()
    elif page == "register":
        register()
    elif page == "post":
        post_page()
    elif page == "edit":
        edit_page()
    elif page == "me":
        profile()
    elif page == "feedback":
        feedback_page()
    elif page == "analytics":
        analytics_page()
    else:
        not_found()
    footer()
    if api_enabled():
        ui_tracking.flush(api_request)


if __name__ == "__main__":
    main()
