#!/bin/bash

echo "🏥 Hospital Fee MCP Server 설치 시작..."

# 가상환경 생성
echo "📦 Python 가상환경 생성 중..."
python3 -m venv venv

# 가상환경 활성화
echo "🔧 가상환경 활성화 중..."
source venv/bin/activate

# 의존성 설치
echo "📚 의존성 설치 중..."
pip install -r requirements.txt

# Playwright 브라우저 설치
echo "🌐 Playwright 브라우저 설치 중..."
playwright install chromium

echo ""
echo "✅ 설치 완료!"
echo ""
echo "다음 단계:"
echo "1. ~/.config/claude-code/mcp_settings.json 파일 업데이트"
echo "2. Claude Code 재시작"
echo ""
echo "MCP 설정 예시:"
echo '{'
echo '  "mcpServers": {'
echo '    "hospital-fee": {'
echo '      "command": "'$(pwd)'/venv/bin/python",'
echo '      "args": ["'$(pwd)'/hospital_fee_mcp.py"]'
echo '    }'
echo '  }'
echo '}'
