# opencode promot 2
## 可編改現有之檔案名稱
* app_opencode.py
* catalog_opencode.py

## 規則
    1.可參考其他沒有含"_opencode"之檔案，如果需要改寫，請創立同名但加上"_opencode"。
    2.雖然不可改寫其他沒有含"_opencode"之檔案，但可以引用。
    3.這邊是最新的promot檔案，先以這個為主如果有比這個promot檔案後的數字還小代表是舊版的。
    4.你可以編輯這個Promot_opencode_3.md檔案，但是只能改動"## --你的回答--"以下，你可以寫下你的回覆、需求、需要我提供的東西或資料。


透過驗收後我發現還需要改進的地方：

    1.我測試登入介面了，我發現在我的帳號裡面的st-emotion-cache-ftw8ba e1ac7blb3應該是在"個人中心"底下，用來告知使用者在哪個介面，有"我的收藏"、"我的刊登"、"訊息"、"通知"和"設定"，假設我今天在"我的收藏"時，我會看不到"我的收藏"的字樣。

    目前應該剩下這個可以改進的地方。

## 後端串接

    我將後端的相關資料放在下方，這個是我已經部屬上去github的版本，請你幫我串接後端。
    如果有其他需求請在 --你的回答-- 下方補充


## 提供後端相關資訊
    "C:\Users\kao\Desktop\coding\python\UI_designing\django_project"

## --你的回答--

- 2026-11-01（後續授權）：已在 django_project 補齊 REST API、初始遷移與隔離測試；前端預設使用 `http://127.0.0.1:8000/api`，正式網址可用 Streamlit secrets 的 API_BASE_URL 或 CL_TAIPEI_API_BASE_URL 環境變數指定。
- 五組測試通過，包含前端實際連線函式與 Django 端點的合約測試、JWT rotation、權限、草稿、收藏、私訊、通知、檢舉與圖片格式拒絕。沒有改動正式 PostgreSQL 資料。
- Render 尚需提交／部署新後端並執行 migrate。完整操作見 django_project/INTEGRATION.md；此回覆以下較早的「API 缺失」紀錄描述的是修改前狀態。
- 待提供：正式 Email 服務（驗證信／密碼重設）、正式媒體持久儲存設定。目前支援單張封面，尚未實作多圖。

- 2026-11-01 串接檢查：Render 網域的 `/api/listings/` 回傳 404。目前本機 `django_project/config/urls.py` 僅註冊 `/admin/`；`marketplace` 中缺少先前版本的 views、serializers、models 與 urls。需確認／還原包含 REST API 的後端版本，再部署該版本才能完成串接。
- 本次已修正前端 API 位址正規化、JWT refresh rotation、登入後接續收藏／刊登／個人中心，以及請求錯誤提示。完整端到端驗證仍待後端 API 可用。

- 已將 `app_opencode.py` 接上 Django REST API。請在 Streamlit 部署環境設定 `API_BASE_URL`（例如 `https://你的網域/api`）；目前提供的本機 Django 專案路徑未包含可供前端呼叫的已部署 API 網址。
- 未設定 `API_BASE_URL` 時，介面會繼續使用 mock 模式，方便 UI 驗收；設定後會使用 JWT 串接登入、註冊、貼文、收藏、私訊、檢舉、通知與設定。
