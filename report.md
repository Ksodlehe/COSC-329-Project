# Mapping the Python Question–Answer Network on Stack Overflow with Bloom’s Taxonomy

COSC 329 Project Report · Jordyn Campen · 98188279 · 13/12/2026

Repository: https://github.com/Ksodlehe/COSC-329-Project/

## 1. Overview

Stack Overflow is essentially a large social network of people that ask questions and others that answer them. This behaviour is a fairly interesting one, and as such this project asks the following questions:
- Which users answer each other the most, and who are the most influential answerers and askers? 
- Do the most influential users change as we analyse more and more questions?
- Does the cognitive level of a question, as described by Bloom’s Taxonomy, affect that pattern?

To answer these, we take the following steps:
1) A scraper that collects the top n voted #python questions and their answers through the Stack Exchange API
2) A classifier that assigns each question a Bloom level
3) A directed answerer -> asker graph with visualisations
4) Graph metrics that rank users.

In order to see how the size of the question pool affects the results, I ran the pipeline on four quations pool sizes: the top 1k, 10k, 100k and 1m questions. (This was actually completely optional, but I thought it would be interesting) 

## 2. Completed Features
| Step | Feature | Status | Where |
| --- | --- | --- | --- |
| 1.| Stack Exchange Question & Answer Scraper | Complete | `stackExchange.py` |
| 2.| Bloom taxonomy       | Complete | `bloom.py`, `text.py`, `bloom.json` |
| 2.| Bloom trend graphs | Complete | `bloomGraph.py` |
| 3.| Directed graph, answerer to asker  | Complete* | `basicGraph.py`, `userNode.py` |
| 3.| Bloom-level graphs     | Complete | `basicGraph.py` |
| 3/4.| Graph metrics        | Complete | `graphMetrics.py` |
| 4.| Output file listing the best user for each metric | Not completed | n/a |
| 4.| Visualisation of the metrics | Not completed | `metricsGraph.py` (stub) |

*There is a known bug for the directed graph labels.

The two unfinished items are described in the README under Project Status. The metric values themselves are computed and saved to CSV for every pool and every Bloom level, so the missing items only affect the presentation of results, none of the actual analysis is hurt.

## 3. Methods

### 3.1 Data collection

Questions are requested from the Stack Exchange API for the tag `python`, sorted by votes in descending order. A custom API filter includes each question’s body and answers in the same response, which keeps the number of requests down. 

Each question is saved with its id, asker, title, cleaned body, score, answer count, accepted-answer id and creation date. Each answer is saved with its id, question id, answerer, asker, score and acceptance flag. Posts by deleted users have no user id and are skipped.

Two features make large pools practical. 
1. The first is rate-limit handling: requests are spaced at least 0.15 seconds apart, the API’s own `backoff` value is respected, and throttling errors are retried with exponential waits, except for daily-limit errors, which stop the run. 
2. The second is checkpointing, which saves the current progress to a `.pkl` file every set amount of question (I have it set to every 50_000). Body text is cleaned by removing HTML tags, decoding entities and removing commas before it is written to CSV.
### 3.2 Bloom classification

Each question is assigned one of the six levels of the revised Bloom’s Taxonomy: Remembering, Understanding, Applying, Analyzing, Evaluating and Creating. Classification is rule-based. `bloom.json` lists action verbs for each level together with a weight. The weights for each Bloom level is just simply 1.0, however it would be interesting to experiment with differing weights.

To perform the classification, a question’s title and body are cleaned, split into tokens (optionally lemmatised with NLTK), and each token that matches a level’s verb list adds that verb’s weight to the level’s score. Title matches are multiplied by a title weight of 1.0 and body matches by a body weight 0.3. The title and body are also truncated to 500 characters. The level with the highest total wins. If there is a tie, the higher level wins, and if no verb matches, the question defaults to Understanding.

The classifier has no *learned parameters*, and the verb lists and weights were set by hand. The weights and truncation limit were chosen so the results line up more with what we expect. The process for this was truthfully pretty arbitrary and not rigorous at all, so that is definitely something to improve in the future. Overall weighting the title more than the body was a result of thinking that the title should reflect the contents of the body closely, so any verbs in there would reflect the text as a whole, whereas the body can tned to just be word-salad.

### 3.3 Graph construction
#### 3.3.1 Main Graphs
The main graph is directed, an edge points from the answerer to the asker, and its weight is the number of distinct questions that the answerer answered for that asker. Duplicate answers to the same question are counted once. Self-answers do not create edges, but they count towards a user’s activity (questions asked plus answers given), which sets node size.

To keep each drawing readable, we pool the top 200 most active users into a "candidate pool". The least-connected users are then removed until only the requested number of nodes (25) remains, and the strongest links are kept up to the requested edge limit.

In single-level mode the questions are filtered to one Bloom level before the graph is built. In all-levels mode each Bloom level has its own arrow style. In "all" mode, there is a discrepancy between the number of links and number of arrows shown. This is because each link includes all of the respective bloom level arrows, which tend to be around 5 arrows per Q&A pair. Thus, the "all" graphs have a lot less links between users to keep the graph readable.

#### 3.3.2 Bloom Stats Graph
The Bloom stats graph is an optional set of visuals I chose to do in order to analyse the trends of Bloom Taxonomy better. To construct these, we simply take the bloom stats csv files generated by `bloom.py` and put the values into a pie chart. I also created a trendline for each level across the question pool sizes to see how the Taxonomy breakdown shifts the more questions we parse.
 

### 3.4 Graph metrics

For every drawn graph we compute:

- **In-degree centrality:** the share of the other users in the graph who answered this user’s questions.
- **Out-degree centrality:** the share of the other users in the graph whom this user answered.
- **Hub score (HITS):** high when a user answers the users who are the strongest authorities.
- **Authority score (HITS):** high when a user’s questions are answered by the strongest hubs.

HITS uses answer counts as edge weights. The weighted in-weight and out-weight (total questions asked and answered inside the graph) are also saved. Metrics depend on who is in the current graph, so each Bloom level has its own file.

## 4. Testing

### 4.1 Testing criteria

I used AI to help me write automated unit tests with `pytest` for the four modules that contain the project’s logic: `stackExchange.py`, `bloom.py`, `text.py` and `graphMetrics.py`. A test passes when every assertion in it holds. The plotting code in `basicGraph.py`, `bloomGraph.py` and `metricsGraph.py` is not unit tested, because its output is an image. I checked those images by eye instead, and I describe that in Section 4.4.

### 4.2 Test data

The test data is built inside the tests, so nothing needs to be downloaded and no network connection is used. The Stack Exchange tests use hand-written JSON that has the same shape as an API response, and the HTTP calls are replaced with fake responses. The Bloom tests use a small generated `bloom.json` with one verb per level. The metrics tests use a three-user graph in which every expected value can be worked out by hand.

### 4.3 What is tested

| Module | What the tests check |
| --- | --- |
| `stackExchange.py` | HTML, entity and comma cleaning; question and answer parsing; deleted users skipped; the API wrapper adds the site and key, and stops on a daily limit; `fetchPosts` walks multiple pages and stops at the question limit; CSV round trip |
| `bloom.py` | Verb loading and cleaning; scores equal hits times weight; the highest-scoring level wins; title counts more than body; default level when no verb matches; a full run of `labelQuestions` that writes the labelled CSV and the stats file |
| `text.py` | Lower-casing and punctuation removal; lemmatisation of verbs while keeping “are” |
| `graphMetrics.py` | Column layout; in-weight and in-degree values; HITS scores sum to one and the expected user is the top authority; a graph with no edges is rejected; the CSV is saved |

Results: 13 tests passed, 1 expected failure. The expected failure is a test for the known bug in which usernames keep their HTML entities. It is marked as an expected failure so that it will start passing once the bug is fixed. To run the tests, press Run on `src/run/runTests.py`.

### 4.4 Visual checks

For the graphs I generated every output (no Bloom level, all levels, and each single level) for the 1k pool and checked that the node sizes follow activity, the arrow widths follow weights, the legends match, and each Bloom level has a distinct arrow style. Everything aligned with what I excepted except for some of the usernames, which as previously mentioned have an issue with HTML encoding.

## 5. Results

### 5.1 Bloom distribution 
<figure>
    <img src="outputs/images/stats_graph/python_1k.png" width="500"/>
    <figcaption>Bloom Taxonomy distribution for the top 1_000 #python questions</figcaption>    
</figure>
<figure>
    <img src="outputs/images/stats_graph/python_1m.png" width="500"/>
    <figcaption>Bloom Taxonomy distribution for the top 1_000_000 #python questions</figcaption>    
</figure>
<figure>
    <img src="outputs/images/stats_graph/trendline.png" width="500"/>
    <figcaption>Bloom Taxonomy distribution trended across #python question pools</figcaption>
</figure>
It is quite interesting to see how the Bloom distributions shift across pool sizes. Applying goes up drastically as we look at more questions, while Understanding decreases. This implies that the most popular questions have a fairly decent split of the taxonomy levels, while the less popular questions are more oriented around Applying than anything else.


### 5.2 Network Structure
<figure>
    <img src="outputs/images/basic_graph/python_1k/Default.png" width = "500"/>
    <figcaption>The top 25 most active users for the top 1_000 #python quesitons</figcaption>
</figure>
<figure>
    <img src="outputs/images/basic_graph/python_1k/all.png" width = "500"/>
    <figcaption>Same graph as before, but now the bloom levels are shown.</figcaption>
</figure>
<figure>
    <img src="outputs/images/basic_graph/python_1m/Default.png" width = "500"/>
    <figcaption>The top 25 most active users for the top 1_000_000 #python quesitons</figcaption>
</figure>
Rather than taking the typical approach of having the directed asker-answerer graph be a "spring" layout, I decided to go for a circular one instead. This was done to better represent the interconnected nature of the top users.

The graphs tells us a lot about how the structure of StackExchange works, and in particular the 1_000_000 graph you can clearly see how there are:
* answerers that have answers extended to a variety of other users (jezrael)
* answerers that have answeres extended to only a couple users (Martin Pieters)
* askers that ask a bunch of questions that most of the top answerers converge on (piRSquared, coldspeed95, alvas, David542)

Further, it appears that people that answer a bunch of questions don't have many asked questions.


### 5.3 Metrics 

Below is a table for the top 5 users by each metric for the 1_000_000 question pool's "Default" pool.
| Position | In-degree | Out-degree | Hub | Authority |
| --- | --- | --- | --- | --- |
| 1.  | 0.375 - coldspeed95   | 0.166 - jezrael | 0.166 - Divakar | 0.288 - piRSquared | 
| 2.  | 0.333 - piRSquared   | 0.166 - Martijn Pieters | 0.131 - Martijn Pieters | 0.201 - wim| 
| 3.  | 0.292 - David542   |  0.166 - user2357112 | 0.127 - user2357112 |   0.155 - coldspeed95 | 
| 4.  | 0.250 - alvas   | 0.125 - unutbu | 0.116 - jezrael | 0.120 - alvas | 
| 5.  | 0.125 - wim | 0.125 - hpaulj | 0.085 - MaxU - stand with Ukraine | 0.057 - David542 | 

It is interesting that no one leads more than one category, but the people who show up in one category tend to show up in at least one other. In-degree and authority list the same five people, and out-degree and hub share three of their five (jezrael, Martijn Pieters and user2357112). The two groups don't overlap at all: nobody in the top 5 for in-degree or authority is in the top 5 for out-degree or hub. This implies that the people who answer the most tend to ask very little, which is to be expected and is what we saw in the directed graphs.

## 6. Discussion

### 6.1 Were the results expected?

I expected a few very active users to dominate, because online communities usually have a small group of heavy contributors and many occasional ones. This assumption was partially reflected by my results, however the top answerers were actually fairly spread out. There were definitely some users that were much more active than others (e.g. jezrael with an activity score of nearly 20k), however I would say the diversity was more than I expected.

I also expected the Bloom distribution to lean towards the lower levels, since many popular Python questions are just asking how to do something or what something means. This is mostly what we saw, however I think the distribution I got was unexpected. I anticipated that "Remembering" or "Understanding" would be at the top of the distribution due to the nature of the asked questions, however these questions were more often classified as "Applying". This classification does make sense, as a lot of questions are of the form "How do I do _?" or "What does _ do?", but it just definitely wasn't expected to be at the top.

Lastly, the way the distribution changes over the pool sizes was quite unexpected. I most definitely did not expect the "Analyzing" and "Creating" classifications to increase as we increased the pool size, and actually expected the opposite. Perhaps this speaks to the nature that most people viewing Stack Exchange questions have a baseline knowledge of the language, and thus the more simple questions get pushed to the top, while more analytical questions get pushed to the bottom because they are more niche / complex

### 6.2 Interpretation

Both the metrics table and the answerer -> asker graphs show that the users who answer a lot of questions don't ask many. In the graphs, the users with the highest out-degree (jezrael, Martijn Pieters, user2357112) all have a lot of wide arrows coming out of them, which means lots of answering. The users with high in-degree (coldspeed95, piRSquared, David542) have the opposite, with arrows coming in. Almost none of the heavy answerers have answers going to them. One of the few exceptions is jezrael, who gets answers from Divakar.

The HITS scores add some detail on top of the degree counts. coldspeed95 is answered by the most distinct users, but piRSquared has the highest authority, and wim is only fifth on in-degree but second on authority. A likely reason is that piRSquared and wim are answered by the most central answerers, while David542, third on in-degree, gets answers from less central ones and ends up with the lowest authority of the five. This isn't ground-breaking, but it does show that being answered by many users is not the same as being answered by the most popular answerers. One possible reason is that users like David542 ask questions that the most prolific answerers don't know how to answer, or the questions are so simple that the top answerers don't think they're worth the time. I haven't checked either explanation against the actual questions.

The hub column shows the same kind of effect. Divakar has the highest hub score without being in the out-degree top 5, while jezrael, tied for first on out-degree, is only fourth on hub. Martijn Pieters and user2357112 are the only users in the top three of both lists, so they are the most consistently central answerers in this graph. This suggests that some prolific answerers stick to their own subsets of questions and so don't overlap much with the other prolific answerers, though I haven't tested that either.

Overall, the results fit what you would expect from a platform like Stack Exchange: some questions get most of the attention even when they aren't the hardest or most useful, and others get overlooked. Users who ask a lot of questions don't necessarily get frequent answers from the top answerers, while users who only ask a few might get a lot of attention



### 6.3 Limitations

- **Selection bias.** The data used is the highest-voted questions, which tend to be general and old. They are not a random sample of Python questions, so the results describe popular questions and not typical ones. I tried to navigate this by using large pool-sizes, however this is not an effective method.
- **Keyword classifier.** The classifier only looks for matching verbs, so it cannot read context. A question that says “how do I create  _?” would be classified as Creating even though it is a simple lookup question. Further, unmatched questions default to Understanding, which means that level is likely to be inflated. I did not measure accuracy against hand-labelled questions.
- **Known bugs.** Display names keep HTML entities (see Section 4.3). 

### 6.4 Ideas for improvement

- Measure the classifier by hand-labelling a random sample of about 100 questions and reporting precision and recall for each level.
- Replace or support the verb lists with a trained text classifier, or sentence embeddings with a small labelled set, so that context is taken into account.
- Tune the title and body weights and the truncation lengths against that labelled sample.
- Sample questions randomly or by year as well as by votes, to reduce the popularity bias.
- Add PageRank and community detection to the metrics, and finish the metrics visualisations and the best-user output file.
- Fix the known bugs such as decoding HTML entities when saving CSVs.

## 7. Conclusion
This project built a full pipeline that takes raw Stack Exchange data and turns it into a Bloom-labelled, directed answerer -> asker graph with ranking metrics, and I ran it on four pool sizes from 1k to 1m questions. The main finding is that the most active users split fairly cleanly into askers and answerers. The heavy answerers (jezrael, Martijn Pieters, user2357112) rarely ask, and the most-answered users (coldspeed95, piRSquared, David542) rarely answer. The HITS scores added that being answered by many users is not the same as being answered by the most central ones, which degree counts alone can't show. For the Bloom classification, Applying was the most common level, and the mix shifted as the pool grew, with more Analyzing and Creating questions in the larger pools than I expected. I wouldn't lean on that last result too heavily, since the classifier is a hand-weighted verb matcher that I never checked against labelled questions. If I kept working on this, I would first validate the classifier on a hand-labelled sample, then sample questions in a less popularity-biased way, and finally finish the metrics visualisations (Section 6.4).

