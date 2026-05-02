import sys
import os
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_ROOT)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
from app import MCQGraderApp

def main():
    app = MCQGraderApp()
    app.mainloop()
if __name__ == '__main__':
    main()
