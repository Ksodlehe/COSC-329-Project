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
│  │  ├─ metricsGraph.py        # creates a graph to visualise the metrics data (in/out centrality, authority, hub, etc.)
│  │  ├─ bloomGraph.py          # creates a pie and line chart to visualise trends of bloom level distribution
│  │  ├─ userNode.py            # the node class utilised in the basic graph
│  ├─ run/                  # entry points for the main classes
│  └─ tests/                # test cases for code       
├─ data/                    # input/output data for the stack overflow questions / answers (CSV files)
├─ outputs/                 # where the outputs (stats, metrics, graph pngs) get saved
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
