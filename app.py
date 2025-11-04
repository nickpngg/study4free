import flask
import streamlit as st
import chromadb
import fitz  # PyMuPDF
from dotenv import load_dotenv
from pathlib import Path
import ollama
import streamlit.components.v1 as components
import html
import random
import time

icon_path = Path(__file__).parent / "assets" / "nerd.jpg"               #just hard-setting the icon path
print("ICON EXISTS:", icon_path.exists())

st.set_page_config(page_title="Study4Free", page_icon=str(icon_path), layout="wide")

st.title("Study4Free - Free & Local AI Study-Buddy")

uploaded_file = st.file_uploader("Please upload your lecture slides (as PDF)", type=["pdf"])

def generate_summ(text: str) -> str:                                        #takes string of lecture text, sends prompt as instruction to model, max 6000 chars
    prompt = f"""                       
    you are a helpful study assistant, ensure you summarize the following lecture slides to conscise, organized study notes.
    ensure you keep formulas, definitions, and examples when/if they appear

    Lecture text:
    {text[:6000]}
    """
    response = ollama.chat(model="mistral", messages=[{"role": "user", "content": prompt}])     #use mistral model
    return response["message"]["content"]

def generate_flash(text: str) -> str:                       #similar as above, takes string of lecture text, sends prompt, max 6000 chars
    prompt = f"""
    you are a helpful study assistant, make a list of short, conscise flashcards from the content in the following lecture slides.
    each flashcard should only have ONE short question, and ONE conscise answer, focus on definitions, fundamental ideas, or short concepts.
    format the output as:
    Q: [question]
    A: [answer]

    Lecture text:
    {text[:6000]}
    """
    response = ollama.chat(model="mistral", messages=[{"role": "user", "content": prompt}])     #use mistral model
    raw_output = response["message"]["content"]

    #parsing flashcards into questions and answers
    cards = []
    for line in raw_output.splitlines():
        if "Q:" in line:
            quest = line.replace("Q:", "").strip()
        elif "A:" in line:
            ans = line.replace("A:", "").strip()
            cards.append((quest, ans))
    return cards

def render_flash(cards):                        #displays cards, will flip card on user click
    st.markdown("""
        <style>
        .flash{
            background-color: transparent;
            width: 250px;
            height: 150px;
            perspective: 1000px;
            display: block;
            margin: 20px auto;
            cursor: pointer;
        }
        .flash-inner{
            position: relative;
            width: 100%;
            height: 100%;
            text-align: center;
            transition: transform 0.6s;
            transform-style: preserve-3d;
        }
        .flash input{
            display: none;
        }
        .flash input:checked + .flash-inner{
            transform: rotateY(180deg);
        }
        .flash-front, .flash-back{
            position: absolute;
            width: 100%;
            height: 100%;
            -webkit-backface-visibility: hidden;
            backface-visibility: hidden;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2);
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }
        .flash-front{
            background-color: #ffffff;
            color: #333;
        }
        .flash-back{
            background-color: #4a90e2;
            color: white;
            transform: rotateY(180deg);
        }
        </style>
    """, unsafe_allow_html=True)
        
    for i, (quest, ans) in enumerate(cards):
        st.markdown(
            f"""
            <label class="flash">
            <input type="checkbox" id="card{i}">
                <div class="flash-inner">
                    <div class="flash-front">
                        <h4>Q:</h4>
                        <p>{quest}</p>
                    </div>
                    <div class="flash-back">
                        <h4>A:</h4>
                        <p>{ans}</p>
                    </div>
                </div>
            </label>
            """, unsafe_allow_html=True
        )

def generate_quiz(text: str) -> str:
    prompt = f"""
    you are a helpful study assistant, make a set of short multiple choice-style questions based on the lecture content provided.
    each multiple choice question should have exactly 4 options (a-d), one being 100% correct, and three being somewhat reasonable but incorrect.
    focus on important definitions, and fundamental ideas.
    randomize the correct answer position (do not always make it 'a')
    format the output STRICTLY as:
    Q: [question]
    a: [option]
    b: [option]
    c: [option]
    d: [option]
    Answer: [letter of correct option]
    Lecture text:
    {text[:6000]}
    """
    response = ollama.chat(model="mistral", messages=[{"role": "user", "content": prompt}])     #use mistral model
    raw_output = response["message"]["content"]
    
    #parsing the output to a usable structure:
    quiz = []
    current_quest = None
    current_opts = {}
    current_ans = None
    
    for line in raw_output.splitlines():
        line = line.strip()
        if line.startswith("Q:"):
            if current_quest and current_opts and current_ans:              #save previous question (if it exists)
                quiz.append({"question": current_quest, "options": current_opts, "answer": current_ans})
            current_quest = line.replace("Q:", "").strip()
            current_opts = {}
            current_ans = None
        elif any(line.startswith(f"{opt}:") for opt in ["a", "b", "c", "d"]):
            label = line[0]
            ans_text = line[2:].strip()
            current_opts[label] = ans_text
        elif line.lower().startswith("answer:"):
            current_ans = line.split(":", 1)[1].strip().lower()
    if current_quest and current_opts and current_ans:                  #add last question
        quiz.append({"question": current_quest, "options": current_opts, "answer": current_ans})
    
    return quiz

#main app below
if "flash_index" not in st.session_state:
    st.session_state.flash_index = 0
    
if uploaded_file:
    st.success("File uploaded successfully!")
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    text = "".join(page.get_text("text") for page in doc)

    tab1, tab2, tab3 = st.tabs(["Study Notes", "Flashcards", "Quiz"])                      #study note and flashcard options
    with tab1:
        st.header("Study Notes")
        if st.button("Generate Study Notes"):
            with st.spinner("Making notes from lecture slides (w/Mistral)..."):
                notes = generate_summ(text)
            st.subheader("Generated Notes:")
            st.write(notes)
    
    with tab2:
        st.header("Flashcards")
        if st.button("Generate Flashcards"):
            with st.spinner("Making flashcards from lecture slides (w/Mistral)..."):
                flashcards = generate_flash(text)
            st.session_state.flashcards = flashcards
            st.session_state.flash_index = 0
            
        if "flashcards" in st.session_state:            #if flashcards exist, show user
            cards = st.session_state.flashcards
            idx = st.session_state.flash_index
            quest, ans = cards[idx]
        
            render_flash([(quest, ans)])            #render a single card
        
            col1, col2, col3 = st.columns([1, 2, 1])                #nav buttons
            #kinda self-explanatory, basically one column (button) for previous flashcard, one for the next
            with col1:                                              
                if st.button("<- Previous") and idx > 0:
                    st.session_state.flash_index -= 1
                    st.rerun()
        
            with col3:
                if st.button("Next ->") and idx < len(cards) -1:
                    st.session_state.flash_index += 1
                    st.rerun()
            st.caption(f"Flashcard {idx + 1} of {len(cards)}")
        
            shuffle_col = st.columns([1, 1, 1])
            with shuffle_col[1]:                                #use "middle" column for shuffle
                if st.button("Shuffle Flashcards"):
                    random.shuffle(st.session_state.flashcards)
                    st.session_state.flash_index = 0
                    st.toast("Deck Shuffled!")
                    time.sleep(1)           #let "Deck Shuffled!" pop up actually appear
                    st.rerun()
            
    with tab3:
        st.header("Multiple-Choice Quiz")
        if st.button("Generate Quiz"):
            with st.spinner("Generating multiple-choice quiz (w/Mistral)..."):
                quiz = generate_quiz(text)
            st.session_state.quiz = quiz
            st.session_state.show_results = False

        if "quiz" in st.session_state:
            quiz = st.session_state.quiz 
            
            mode = st.radio("Select quiz mode", ["Practice Mode (instant feedback)", "Exam Mode (feedback after submission)"], key="quiz_mode")
            st.divider()
            
            user_answers = {}
            
            if "Practice" in mode:
                for i, q in enumerate(quiz):
                    st.write(f"**Q{i+1}: {q['question']}**")
                    choice = st.radio(f"Select your answer for Q{i+1}", 
                                       [f"{opt}) {val}" for opt, val in q["options"].items()], 
                                       key=f"q{i}_choice",
                                       index=None)
                    if choice:
                        user_ans = choice[0].lower()        #only need to store the letter
                        correct_ans = q["answer"]
                        if user_ans == correct_ans:
                            st.success(f"Q{i+1}: Correct! ({correct_ans}) {q['options'][correct_ans]}")
                        else:
                            st.error(f"Q{i+1}: Incorrect. Correct answer was: ({correct_ans}) {q['options'][correct_ans]}")
            else:
                for i, q in enumerate(quiz):
                    st.write(f"**Q{i+1}: {q['question']}**")
                    user_choice = st.radio(f"Select your answer for Q{i+1}", 
                                           [f"{opt}) {val}" for opt, val in q["options"].items()], 
                                           key=f"q{i}_choice",
                                           index=None)          #will auto-select 'a' if not set to None
                    if user_choice:
                        user_answers[i] = user_choice[0].lower()            #only need to store the letter
            
                if st.button("Submit Quiz"):
                    correct = 0
                    total = len(quiz)
                    for i, q in enumerate(quiz):
                        correct_ans = q["answer"]
                        user_ans = user_answers.get(i, None)
                        if correct_ans not in q["options"]:
                            st.warning(f"Q{i+1}: Skipped or invalid answer key ('{correct_ans}') from model.")
                            continue
                        if user_ans == correct_ans:
                            correct += 1
                            st.success(f"Q{i+1}: Correct! ({correct_ans}) {q['options'][correct_ans]}")
                        else:
                            st.error(f"Q{i+1}: Incorrect. Correct answer was: ({correct_ans}) {q['options'][correct_ans]}")
                    st.info(f"Your score: {correct}/{total} ({(correct/total)*100:.1f}%)")
    