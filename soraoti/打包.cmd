@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto python
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto py
echo 请安装 Python 3.10 或更高版本，并勾选添加到 PATH。
set "rc=1"
goto done
:python
python -B "tools\打包.py" %*
goto result
:py
py -3 -B "tools\打包.py" %*
:result
set "rc=%errorlevel%"
:done
popd
if "%~1"=="" pause
exit /b %rc%
