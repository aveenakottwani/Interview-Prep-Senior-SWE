"""

Design and implement an InvertedIndex data structure with the following methods:

Add documents using add(String doc).

Implement List<String> search(String word) to look up documents containing a given word (case-insensitive).
For example:

search("pizza") should return: {"Pizza delivery service", "Pizza is delicious"}
Implement delete(String doc) to remove a previously added document.

Implement advanced search functionality:
List<String> advancedSearch(List<String> words, String operator)

operator can be "AND" or "OR"
If "AND", return all documents containing all the given words
If "OR", return all documents containing any of the given words
For example:

After adding the two pizza-related documents above,
advancedSearch(["pizza", "delivery"], "AND") should return {"Pizza delivery service"}

"""
import re
from collections import defaultdict


class InvertedIndex:
    def __init__(self):
        self.doc_index=0
        self.doc_to_index={}
        self.index_to_doc={}
        self.index = defaultdict(set)

    def _get_words(self,doc:str)->None:
        return set(re.findall(r"[a-z0-9]+", doc.lower()))


    # Add documents using add(String doc).
    def add(self,doc:str):

        if doc not in self.doc_to_index:
            self.doc_to_index[doc]=self.doc_index
            self.index_to_doc[self.doc_index]=(doc)

            # add to each word in doc
            for word in self._get_words(doc):
                self.index[word].add(self.doc_index)
            self.doc_index += 1

    # Implement List<String> search(String word) to look up documents containing a given word (case-insensitive).
    # For example:
    # search("pizza") should return: {"Pizza delivery service", "Pizza is delicious"}
    def search(self,word:str)-> list[str]:
        indexes= list(self.index.get(word.lower(), ()))
        return [self.index_to_doc[i] for i in indexes]

    # Delete doc if present
    def delete(self, doc:str)-> bool:
        if doc not in self.doc_to_index:
            return False
        doc_idx=self.doc_to_index[doc]
        for word in self._get_words(doc):
            docs_set=self.index[word]
            docs_set.discard(doc_idx)
            # remove the word, if it doesn't exist in any doc
            if len(docs_set)==0:
                del self.index[word]
        del self.doc_to_index[doc]
        return True


    # Implement advanced search functionality:
    # List<String> advancedSearch(List<String> words, String operator)
    #     operator can be "AND" or "OR"
    # If "AND", return all documents containing all the given words
    # If "OR", return all documents containing any of the given words
    # For example:
    #
    # After adding the two pizza-related documents above,
    # advancedSearch(["pizza", "delivery"], "AND") should return {"Pizza delivery service"}

    def advancedSearch(self,words:list[str], operator:str)->list[str]:
        docs_indexes_set=[self.index.get(word.lower(),set())  for word in words]

        if operator=="AND":
            indexes= list(set.intersection(*docs_indexes_set))
            return [self.index_to_doc[i] for i in indexes]

        elif operator=="OR":
            indexes=  list(set.union(*docs_indexes_set))
            return [self.index_to_doc[i] for i in indexes]
        else:
            return []

idx = InvertedIndex()
idx.add("Pizza delivery service"); idx.add("Pizza is delicious")

assert set(idx.search("PIZZA")) == {"Pizza delivery service", "Pizza is delicious"}


assert idx.advancedSearch(["pizza", "delivery"], "AND") == ["Pizza delivery service"]
assert set(idx.advancedSearch(["delivery", "delicious"], "OR")) == {"Pizza delivery service", "Pizza is delicious"}
assert idx.advancedSearch(["pizza", "sushi"], "AND") == []
assert idx.delete("nope") is False
assert idx.delete("Pizza delivery service") is True
assert idx.search("delivery") == []
assert "delivery" not in idx.index          # no leaked empty entry
