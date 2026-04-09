from engine import generate_quiz
import traceback

try:
    print("Generating...")
    res = generate_quiz("This is a simple context about NLP and transformers. Transformers use attention.", 1, 50, 25, 25)
    print("Result:", res)
except Exception as e:
    print("Error:", e)
    traceback.print_exc()
