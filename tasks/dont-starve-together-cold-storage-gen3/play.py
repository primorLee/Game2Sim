"""Run with the python.sh in a local Isaac Sim 4.5 installation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from env.trial import main

if __name__=='__main__':
    main()
