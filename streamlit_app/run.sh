#!/bin/bash
# ABOUTME: Script to run the Medhastra Streamlit testing interface
# ABOUTME: Checks dependencies and starts the Streamlit application

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🏥 Medhastra Streamlit Testing Interface${NC}"
echo "========================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}❌ pip is not installed${NC}"
    exit 1
fi

# Check if streamlit is installed
if ! python3 -c "import streamlit" &> /dev/null; then
    echo -e "${YELLOW}⚠️  Streamlit not found. Installing dependencies...${NC}"
    pip3 install -r requirements.txt
fi

# Check if backend is running
echo -e "${YELLOW}🔍 Checking backend connection...${NC}"
if curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health | grep -q "200"; then
    echo -e "${GREEN}✅ Backend is running${NC}"
else
    echo -e "${YELLOW}⚠️  Backend not detected at http://localhost:8000${NC}"
    echo "Please ensure the backend is running:"
    echo "  cd ../backend"
    echo "  docker-compose up -d"
    echo "  uvicorn src.main:app --reload"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Start Streamlit
echo -e "${GREEN}🚀 Starting Streamlit app...${NC}"
echo ""
streamlit run app.py --server.port 8501 --server.address localhost