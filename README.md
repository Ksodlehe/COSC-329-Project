# Stack Exchange QA Project
This project analysed the top 1k, 10k, 100k, and 1m #python questions on Stack Exchange to determine which users answer each other the most / are the most active for this given tag. 

## Project layout

```bash
Project/
├─ src/
│  ├─ main/                 # core code (userNode, basicGraph, bloom, text, stackExchange)
│  │  ├─ stackExchange.py       # parsing / scraping of stack exchange questions for a tag
│  │  ├─ bloom.py               # performs bloom taxonomy on an input file.
│  │  ├─ text.py                # handles the cleaning and stemming of text. Used in bloom.py
│  │  ├─ basicGraph.py          # handles the creation of directed graphs to visualise the data
│  │  ├─ metricsGraph.py        # creates a graph to visualise the metrics data (in/out centrality, authority, hub, etc.)
│  │  ├─ bloomGraph.py          # creates a pie and line chart to visualise trends of bloom level distribution
│  │  ├─ userNode.py            # the node class utilised in the basic graph
│  ├─ run/                  # entry points for the main classes
│  └─ test/                 # test cases for code       
├─ data/                # input/output data for the stack overflow questions / answers (CSV files)
├─ outputs/             # where the outputs (stats, metrics, graph pngs) get saved
├─ pyproject.toml
├─ bloom.json           # json file containing weights and verbs for bloom taxonomy
├─ report.md            # the project report 
```

### Data
Note that the .csv files for the questions and answers would get extremely large as we increased the pool size. Because of this, I have only included the file with the top 1k #python questions, their associated answers, and the questions classified using Bloom Taxonomy.

Questions: `data/raw/python_1k_Q.csv`\
Answers: `data/raw/python_1k_A.csv`\
Bloomed: `data/bloom/python_1k_Q.csv`

### Outputs
The outputs for all question pools are included in this repository. 
* Bloom Stats `outputs/bloom_stats/`
  * Contains the data showing how the Bloom Taxonomy Levels get split up for the given question pool
* Graph Metrics `outputs/graph_metrics/python_<#>/`
  * Contains the graph metrics for each directed graph, split up int No bloom (`Default.csv`), All Bloom (`all.csv`), Single Bloom levels (`<Bloom Level>.csv`)
  * Note that the metrics for No Bloom and All Bloom is functionally equivalent.
  * Currently the output files do not state which user is the best in each category, but its not hard to determine that manually by looking at the files.

* Images `outputs/images`
  * Directed Graphs `./basic_graph/python_<#>/`
    * Contains the directed graphs for No bloom (`Default.png`), All Bloom (`all.png`), Single Bloom levels (`<Bloom Level>.csv`)
  * Metrics Graphs `./metrics_graph/python_<#>/`
    *  Not Implemented.
  * Bloom Stats `./stats_graph/`
    * Plots the bloom stats of each pool as a pie chart `python_<#>.png`
    * Plots a trendline of the stats breakdown across all pools `trendline.png`  

## Requirements

Python version 3.10 or greater.
The python packages **networkx**, **numpy**, **pandas**, **matplotlib**, **requests**, **nltk**, **scipy**, **pytest** are all required.

## Setup

If you would like to install the code to mess around with it / use it to obatin results for other stack exchange tags, then the steps below document how to set up the code on your own (Windows) machine.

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

**macOS / Linux (untested)**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install the project
 
```bash
pip install -e .
```

### 4. Configure Environment Variables
In order to pull data from StackExchange you need to generate your own API Key (you may do this for free!), and then add it to a `.env` file. 

Provided is a `.env.example` file to show the required structure of the `.env` file.

## Running the Code
Run each script from the project root with the virtual environment active.
 
```bash
python src/run/runStackExchangeData.py  # fetch data and write the question + answer CSV files
python src/run/runBloom.py              # run the bloom parser on the given questions CSV file
python src/run/runBloomGraph.py         # build and draw the bloom graph given various settings
python src/run/runBasicGraph.py         # build and draw the basic graph given various settings
python src/tests/runTests.py            # run the unit tests
```
 
### In VS Code

1. Open the project folder in VS Code.
2. Press `Ctrl+Shift+P` and choose **Python: Select Interpreter**, then pick the `.venv` one.
3. Open any file in `src/run/` (or `src/tests/runTests.py`) and press the **Run** button.
 
No other settings are needed.

# Project Status
- [x] Question - Answer Scraper
  - [x] Stack Exchange API implementation

- [x] Bloom Taxonomy
  - [x] Verb sets and weights
  - [x] Text score calculations
  - [x] Text classification
  - [x] Trend Graphs
    - [x] Percentage breakdown of Bloom Levels for each question pool
    - [x] Trends across question pools

- [x] Question - Answer Directed Graph
  - [x] Basic layout setup
    - [x] Node sizing
    - [x] Arrow widths
    - [x] Labels*
  - [x] Basic Directed Graph for answerer -> asker
  - [x] Bloom-Level graphs
    - [x] Unique arrow styles for each Bloom Level (only for case where multiple levels are shown at once)

- [ ] Directed Graph Metrics
  - [x] In-degree centrality
  - [x] Out-degree centrality
  - [x] Hub value
  - [x] Authority value
  - [x] Output file
  - [ ] Output file for best values of each metric
  - [ ] Graphs / visualisations

\*There is a known bug for the labels of the graphs. 

# Known Bugs
- [ ] Text Encoding Bug
  - **ISSUE:** Certain characters in the data csv files are represented as html codes rather than the actual character. 
  - **WHERE:** Most notable for the directed graphs, where some usernames have html codes rather than text. It is possible this could be affecting other areas of the code such as textual analysis processes.
  - **CAUSE:** Originates from the lack of encoding in the saving of the csv from `stackExchange.py`
  - **POTENTIAL FIX:** May be able to get away with altering how the text is handled by the graphs and Blooming. Don't want to have to remake all the csv files

# AI Usage
AI was only used to help create adequate unit tests.