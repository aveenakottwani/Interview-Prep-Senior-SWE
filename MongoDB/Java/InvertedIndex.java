import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ConcurrentInvertedIndex {
    private static final Pattern WORD = Pattern.compile("[a-z0-9]+");

    private final AtomicInteger nextId = new AtomicInteger();
    private final ConcurrentHashMap<String, Integer> docToId = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<Integer, String> idToDoc = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, Set<Integer>> index = new ConcurrentHashMap<>();

    private static Set<String> words(String doc) {
        Set<String> out = new HashSet<>();
        Matcher m = WORD.matcher(doc.toLowerCase());
        while (m.find()) out.add(m.group());
        return out;
    }

    public void add(String doc) {
        int id = nextId.getAndIncrement();
        idToDoc.put(id, doc);                              // publish id -> doc first
        if (docToId.putIfAbsent(doc, id) != null) {        // atomic claim: someone else won
            idToDoc.remove(id);
            return;
        }
        for (String w : words(doc)) {
            index.compute(w, (k, s) -> {                   // atomic per word
                if (s == null) s = ConcurrentHashMap.newKeySet();
                s.add(id);
                return s;
            });
        }
    }

    public boolean delete(String doc) {
        Integer id = docToId.remove(doc);                  // atomic claim of the delete
        if (id == null) return false;
        for (String w : words(doc)) {
            index.computeIfPresent(w, (k, s) -> {
                s.remove(id);
                return s.isEmpty() ? null : s;             // remove empty entry atomically
            });
        }
        idToDoc.remove(id);                                // last, so readers can still resolve ids
        return true;
    }

    public List<String> search(String word) {
        Set<Integer> ids = index.get(word.toLowerCase());
        return ids == null ? List.of() : resolve(ids);
    }

    public List<String> advancedSearch(List<String> words, String operator) {
        List<Set<Integer>> sets = new ArrayList<>();
        for (String w : words) {
            Set<Integer> s = index.get(w.toLowerCase());
            if (s != null) sets.add(s);
            else if (operator.equals("AND")) return List.of();   // missing word: no match
        }
        if (sets.isEmpty()) return List.of();

        Set<Integer> result = new HashSet<>();
        if (operator.equals("AND")) {
            sets.sort(Comparator.comparingInt(Set::size));       // smallest first
            for (Integer id : sets.get(0)) {
                boolean inAll = true;
                for (int i = 1; i < sets.size() && inAll; i++) inAll = sets.get(i).contains(id);
                if (inAll) result.add(id);
            }
        } else {                                                  // "OR"
            for (Set<Integer> s : sets) result.addAll(s);
        }
        return resolve(result);
    }

    private List<String> resolve(Collection<Integer> ids) {
        List<String> out = new ArrayList<>();
        for (Integer id : ids) {
            String doc = idToDoc.get(id);
            if (doc != null) out.add(doc);                       // skip docs deleted mid-query
        }
        return out;
    }
}