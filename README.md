Readme · MD
# Stack Exchange QA
 
 
## Project layout
 
```bash
Project/
├─ src/
│  ├─ main/                 # core code (userNode, basicGraph, bloom, text, stackExchange)
│  │  ├─ stackExchange.py       # parsing / scraping of stack exchange questions for a tag
│  │  ├─ bloom.py               # performs bloom taxonomy on an input file.
│  │  ├─ text.py                # handles the cleaning and stemming of text
│  │  ├─ basicGraph.py          # handles the creation of directed graphs to visualise the data
│  │  ├─ userNode.py            # the nodes utilised in the graphs.
│  ├─ run/                  # entry points (runBloom, runGraph, runStackExchangeData)
│  └─ tests/                # test cases for code       
├─ data/                    # input/output data (CSV files)
├─ pyproject.toml
├─ bloom.json               # json file containing weights and verbs for bloom taxonomy
```
 
## Requirements



## Setup
 
The project is installed into a virtual environment in editable mode. This is what lets every script in `src/run/` import from `main` without any `PYTHONPATH` or `sys.path` changes.
 
### 1. Clone the repo
 
```bash
git clone <repo-url>
cd <repo-folder>
```
 
### 2. Create and activate a virtual environment
 
**Windows (PowerShell or cmd):**
 
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install the project
 
```bash
pip install -e .
```
