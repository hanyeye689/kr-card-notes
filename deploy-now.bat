@echo off
chcp 65001 >nul
python build.py
git add .
git commit -m "update site content and sitemap"
git push -u origin main
pause
