import re
from nltk.tokenize import word_tokenize
from nltk import pos_tag
from nltk.stem import WordNetLemmatizer
lemmatizer = WordNetLemmatizer()

class Clean:
    def get_wordnet_pos(self,tag):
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

    def cleanAndStem(self,text):
        return self.stemText(self.cleanText(text))

    def cleanText(self,text):
        text = text.lower()
        text = re.sub(r'[^a-z0-9 ]+', '', text)
        return text

    def stemText(self,text):
        tokens = self.word_tokenize(text)
        tagged_tokens = pos_tag(tokens)
        lemmatized_sentence = []
        for word, tag in tagged_tokens:
            if word.lower() == 'are' or word.lower() in ['is', 'am']:
                lemmatized_sentence.append(word)
            else:
                lemmatized_sentence.append(
                    lemmatizer.lemmatize(word, self.get_wordnet_pos(tag)))
        lemmaText = ' '.join(lemmatized_sentence)
        return lemmaText
