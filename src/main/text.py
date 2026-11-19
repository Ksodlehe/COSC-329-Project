import re
from nltk.tokenize import word_tokenize
from nltk import pos_tag
from nltk.stem import WordNetLemmatizer
lemmatizer = WordNetLemmatizer()

class Clean:
    _CLEAN = re.compile(r'[^a-z0-9 ]+')
    _lemmaCache = {}
    
    @staticmethod
    def get_wordnet_pos(tag):
        if tag.startswith('J'):
            return 'a'
        elif tag.startswith('V'):
            return 'v'
        elif tag.startswith('N'):
            return 'n'
        elif tag.startswith('R'):
            return 'r'
        else:
            return 'n'

    @staticmethod
    def cleanAndStem(text):
        return Clean.stemText(Clean.cleanText(text))

    @staticmethod
    def cleanText(text):
        return Clean._CLEAN.sub('', text.lower())

    @staticmethod
    def stemText(text):
        tokens = word_tokenize(text)
        tagged_tokens = pos_tag(tokens)
        lemmatized_sentence = []
        for word, tag in tagged_tokens:
            if word.lower() == 'are' or word.lower() in ['is', 'am']:
                lemmatized_sentence.append(word)
            else:
                lemmatized_sentence.append(
                    lemmatizer.lemmatize(word, Clean.get_wordnet_pos(tag)))
        lemmaText = ' '.join(lemmatized_sentence)
        return lemmaText

    def fastLemma(token):
        lemma = Clean._lemmaCache.get(token)
        if lemma is None:
            lemma = token if token in ('is', 'am', 'are') else lemmatizer.lemmatize(token, 'v')
            Clean._lemmaCache[token] = lemma
        return lemma
