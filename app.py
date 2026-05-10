import streamlit as st
import json

# Load the questions from your cache
def load_questions():
    with open('questions.json', 'r') as f:
        return json.load(f)

def main():
    st.title("LSAT Interactive Quiz Prep")
    
    questions = load_questions()
    
    # Initialize session state to track score and progress
    if 'current_q' not in st.session_state:
        st.session_state.current_q = 0
        st.session_state.score = 0
        st.session_state.submitted = False

    if st.session_state.current_q < len(questions):
        q = questions[st.session_state.current_q]
        
        st.subheader(f"Question {st.session_state.current_q + 1}: {q['type']}")
        st.write(q['question'])
        
        # User selection
        user_choice = st.radio("Select your answer:", q['options'], key=f"q_{st.session_state.current_q}")
        
        if st.button("Submit Answer"):
            st.session_state.submitted = True
            if user_choice.startswith(q['answer']):
                st.success("Correct!")
                st.session_state.score += 1
            else:
                st.error(f"Incorrect. The correct answer was {q['answer']}.")
            
            st.info(f"**Explanation:** {q['explanation']}")

        if st.session_state.submitted:
            if st.button("Next Question"):
                st.session_state.current_q += 1
                st.session_state.submitted = False
                st.rerun()
    else:
        st.balloons()
        st.header("Quiz Complete!")
        st.write(f"Your final score: {st.session_state.score} / {len(questions)}")
        if st.button("Restart"):
            st.session_state.current_q = 0
            st.session_state.score = 0
            st.rerun()

if __name__ == "__main__":
    main()