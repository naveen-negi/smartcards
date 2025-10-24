#!/bin/bash

echo "🎴 Anki ML - Setup Script"
echo "=========================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✅ Dependencies installed"

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your Anthropic API key!"
    echo "   Get your key from: https://console.anthropic.com"
else
    echo ""
    echo "✅ .env file already exists"
fi

# Create folders
echo ""
echo "📁 Creating folders..."
mkdir -p images processed failed
echo "✅ Folders created"

echo ""
echo "✨ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env and add your ANTHROPIC_API_KEY"
echo "  2. Make sure Anki is running with AnkiConnect installed"
echo "  3. Run: python3 main.py"
echo "  4. Drop book images in the images/ folder"
echo ""
