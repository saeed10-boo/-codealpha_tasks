import streamlit as st
import random
import time
import json
from streamlit_lottie import st_lottie

# Load Lottie animations
def load_lottie_file(filepath):
    with open(filepath, "r") as f:
        return json.load(f)

# Initialize session state
def init_session_state():
    if 'word' not in st.session_state:
        words = {
            'Easy': ['python', 'code', 'game', 'play', 'easy'],
            'Medium': ['hangman', 'streamlit', 'coding', 'developer', 'challenge'],
            'Hard': ['algorithm', 'javascript', 'programming', 'interface', 'complex']
        }
        st.session_state.words = words
        st.session_state.difficulty = 'Medium'
        st.session_state.word = random.choice(words[st.session_state.difficulty]).lower()
        st.session_state.guessed = ['_'] * len(st.session_state.word)
        st.session_state.incorrect_guesses = 0
        st.session_state.guessed_letters = set()
        st.session_state.game_over = False
        st.session_state.win = False
        st.session_state.score = 0
        st.session_state.hint_used = False
        st.session_state.animation_state = "start"
        st.session_state.start_time = time.time()

# Display hangman with animation
def display_hangman(incorrect_guesses):
    hangman_stages = [
        """
          
          
          
          
         
        """,
        """
          
          
          
          
         
        """,
        """
          
          
          
          
         
        """,
        """
          
          
          
          
         
        """,
        """
          
          
          
          
         
        """,
        """
          
          
          
          
         
        """,
        """
          +---+
          |   |
          O   |
         /|\  |
         / \  |
              |
        =========
        """
    ]
    
    # Animate the hangman building process
    if incorrect_guesses > 0:
        for i in range(incorrect_guesses + 1):
            if i > 0:
                st.text(hangman_stages[i])
                time.sleep(0.3)
                st.empty()
        st.text(hangman_stages[incorrect_guesses])
    else:
        st.text(hangman_stages[0])

# Get a hint
def get_hint():
    if not st.session_state.hint_used:
        # Find a letter that hasn't been guessed yet
        word = st.session_state.word
        unguessed_letters = [letter for letter in set(word) if letter not in st.session_state.guessed_letters]
        
        if unguessed_letters:
            hint_letter = random.choice(unguessed_letters)
            # Update the guessed word with the hint letter
            for i, letter in enumerate(word):
                if letter == hint_letter:
                    st.session_state.guessed[i] = hint_letter
            
            st.session_state.hint_used = True
            st.session_state.score -= 1  # Penalty for using hint
            st.success(f"Hint: The word contains the letter '{hint_letter}'!")
            time.sleep(1)
            
            # Check if the player has won after the hint
            if '_' not in st.session_state.guessed:
                st.session_state.game_over = True
                st.session_state.win = True

# Main game function
def main():
    st.set_page_config(page_title=" Hangman", page_icon="🎮", layout="wide")
    
    # Initialize session state
    init_session_state()
    
    # Custom CSS for animations and styling
    st.markdown("""
    <style>
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    .fade-in {
        animation: fadeIn 1s ease-in;
    }
    .pulse {
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0% { transform: scale(1); }
        50% { transform: scale(1.05); }
        100% { transform: scale(1); }
    }
    .hangman-container {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
    }
    .word-display {
        font-size: 32px;
        letter-spacing: 10px;
        font-weight: bold;
        margin: 20px 0;
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header with animation
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<h1 class="fade-in" style="text-align: center; color: #FF4B4B;">🎯 Enhanced Hangman Game</h1>', 
                   unsafe_allow_html=True)
    
    # Game layout
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown('<div class="hangman-container">', unsafe_allow_html=True)
        st.subheader("Hangman Progress")
        display_hangman(st.session_state.incorrect_guesses)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Difficulty selector
        st.subheader("Game Settings")
        difficulty = st.selectbox(
            "Select Difficulty:",
            options=["Easy", "Medium", "Hard"],
            index=["Easy", "Medium", "Hard"].index(st.session_state.difficulty),
            key="difficulty_selector"
        )
        
        if difficulty != st.session_state.difficulty:
            st.session_state.difficulty = difficulty
            st.session_state.word = random.choice(st.session_state.words[difficulty]).lower()
            st.session_state.guessed = ['_'] * len(st.session_state.word)
            st.session_state.incorrect_guesses = 0
            st.session_state.guessed_letters = set()
            st.session_state.game_over = False
            st.session_state.win = False
            st.session_state.hint_used = False
            st.rerun()
    
    with col2:
        # Display word with animation
        st.markdown('<div class="word-display pulse">', unsafe_allow_html=True)
        st.markdown(f"<p style='text-align: center; font-size: 32px;'>{' '.join(st.session_state.guessed)}</p>", 
                   unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Display game info
        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("Incorrect Guesses", f"{st.session_state.incorrect_guesses}/6")
        with col_b:
            st.metric("Score", st.session_state.score)
        
        # Display guessed letters
        if st.session_state.guessed_letters:
            st.write(f"Guessed letters: {', '.join(sorted(st.session_state.guessed_letters))}")
        
        # Game logic
        if not st.session_state.game_over:
            # Input for letter guess
            guess = st.text_input("Enter a letter:", max_chars=1, key="guess_input").lower()
            
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                if st.button("Submit Guess") and guess:
                    if guess in st.session_state.guessed_letters:
                        st.warning("You already guessed that letter!")
                    elif guess.isalpha():
                        st.session_state.guessed_letters.add(guess)
                        
                        if guess in st.session_state.word:
                            # Update the guessed word with the correct letter
                            for i, letter in enumerate(st.session_state.word):
                                if letter == guess:
                                    st.session_state.guessed[i] = guess
                            
                            # Add to score for correct guess
                            st.session_state.score += 1
                            
                            # Check if the player has won
                            if '_' not in st.session_state.guessed:
                                st.session_state.game_over = True
                                st.session_state.win = True
                                # Bonus for winning
                                st.session_state.score += (6 - st.session_state.incorrect_guesses) * 2
                        else:
                            # Increment incorrect guesses
                            st.session_state.incorrect_guesses += 1
                            
                            # Check if the player has lost
                            if st.session_state.incorrect_guesses >= 6:
                                st.session_state.game_over = True
                        st.rerun()
                    else:
                        st.warning("Please enter a valid letter!")
            
            # Hint button
            if st.button("Get Hint (Costs 1 point)") and not st.session_state.hint_used:
                get_hint()
                st.rerun()
        else:
            # Game over message with animation
            if st.session_state.win:
                st.balloons()
                st.success(f"🎉 Congratulations! You guessed the word: {st.session_state.word}")
                st.success(f"Your score: {st.session_state.score}")
            else:
                st.error(f"💀 Game over! The word was: {st.session_state.word}")
                st.error(f"Your score: {st.session_state.score}")
            
            # Play again button
            if st.button("Play Again"):
                for key in list(st.session_state.keys()):
                    if key not in ['words', 'difficulty', 'score']:
                        del st.session_state[key]
                st.rerun()
    
    # Add some fun facts about hangman
    with st.expander("💡 Did you know?"):
        facts = [
            "The game of Hangman originated in Victorian times.",
            "The longest word that can be played in Hangman is 'dichlorodiphenyltrichloroethane' (a chemical compound).",
            "Hangman is often used as a teaching tool for language learners.",
            "The game was first mentioned in print in 1894 in the book 'Traditional Games'."
        ]
        st.write(random.choice(facts))

if __name__ == "__main__":
    main()