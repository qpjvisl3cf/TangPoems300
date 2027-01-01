# 唐詩三百首

《唐詩三百首》免費線上閱讀網站，收錄 320 首詩作與 77 位作者，每首詩一頁，附原文、白話譯文、英譯、注釋、作者簡介與體裁。

## 線上網址

https://qpjvisl3cf.github.io/TangPoems300/

## 內容

- 首頁：按體裁與按作者兩種書目索引，並有「關於本站」說明。
- 詩作頁：每首一頁，含原文、白話譯文、英譯、注釋、作者簡介與體裁，以及上一首／下一首導覽。
- 站點檔案：sitemap.xml、robots.txt、llms.txt、404.html。

## 重建

本專案為純靜態網站，所有頁面與站點檔案（index.html、poems/、assets/style.css、sitemap.xml、robots.txt、llms.txt、.nojekyll、404.html、README.md）皆由 build.py 產生，只使用 Python 標準函式庫：

    python build.py

詩文內文的字型檔（assets/fonts/，每首一檔）由 make_fonts.py 另外產生；詩文改字後須先重跑它，所需套件與字型下載網址見該檔開頭。

## 資料來源

- 原文：Project Gutenberg 電子書 #52323（https://www.gutenberg.org/ebooks/52323）
- 校改參考：中文維基文庫（https://zh.wikisource.org/wiki/唐詩三百首）
- 白話譯文、注釋與作者簡介：由 AI 輔助撰寫，僅供參考
- 英譯：英譯者為曾培慈（Betty Tseng）（https://28utscprojects.wordpress.com/tang320/），採 CC BY-NC-SA 3.0 授權（https://creativecommons.org/licenses/by-nc-sa/3.0/）。本站由 AI 輔助校正過誤譯、文法、拼字與譯名，不代表譯者認可這些修改；本站英譯以同一授權釋出，僅供非營利使用。

## 聲明

本站收錄《唐詩三百首》320 首、77 位作者，每首一頁，含原文、白話譯文、英譯、注釋、作者簡介與體裁；原文據 Project Gutenberg 電子書 #52323，並參照中文維基文庫等校改 22 處錯字；白話譯文、注釋與作者簡介由 AI 輔助撰寫，僅供參考；英譯出自曾培慈（Betty Tseng），採 CC BY-NC-SA 3.0 授權，由 AI 輔助校正；免費閱讀。

詩文內文字型：全字庫正楷體（數位發展部，CNS11643 中文標準交換碼全字庫網站，https://www.cns11643.gov.tw），採 SIL Open Font License 1.1 授權，擷取用字並轉檔；聲明與授權全文見 assets/fonts/OFL.txt。
