Study4Free: 
- A fully local AI-powered study-buddy which helps students create conscise study notes, interactive flashcards,
and multiple-choice quizzes by uploading lecture slides as a PDF
- Runs locally on your machine using the Mistral model trough Ollama, meaning no API keys or internet connection
are required

Features:
- Upload lecture slides in PDF format
- Extracts text and summarizes content into study notes
- Generates flashcards based on lecture content
- Flashcards are interactive (can be flipped via mouseclick)
- Flashcards can be shuffled to randomize order
- Multiple choice practice quizzes
- Practice/Exam modes for quizzes, allowing users to instantly see results, or only after quiz completion

Setup Instructions:
1. Clone the repo:
    - git clone https://github.com/yourusername/study4free.git
    - cd study4free
2. Create (+ activate) a virtual environment:
    - python -m venv venv
    - for windows (powershell): venv\Scripts\activate
    - for macOS/Linux: source venv/bin/activate
3. Install dependencies:
    - pip install -r requirements.txt
4. Install (+ configure) Ollama:
    - you can download ollama from: https://ollama.ai
    - after installation, pull the mistral model (4.4gb): ollama pull mistral
5. Run the app:
    - streamlit run app.py