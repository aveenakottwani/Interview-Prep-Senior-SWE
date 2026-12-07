import java.util.*;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantReadWriteLock;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class RWLockInvertedIndex {
    private static final Pattern WORD = Pattern.compile("[a-z0-9]+");

    private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
    private final Lock readLock = rw.readLock();
    private final Lock writeLock = rw.writeLock();

    // all guarded by rw
    private int nextId = 0;
    private final Map<String, Integer> docToId = new HashMap<>();
    private final Map<Integer, String> idToDoc = new HashMap<>();
    private final Map<String, Set<Integer>> index = new HashMap<>();

    private static Set<String> words(String doc) {
        Set<String> out = new HashSet<>();
        Matcher m = WORD.matcher(doc.toLowerCase());
        while (m.find()) out.add(m.group());
        return out;
    }

    public void add(String doc) {
        writeLock.lock();
        try {
            if (docToId.containsKey(doc)) return;
            int id = nextId++;
            docToId.put(doc, id);
            idToDoc.put(id, doc);
            for (String w : words(doc)) {
                index.computeIfAbsent(w, k -> new HashSet<>()).add(id);
            }
        } finally {
            writeLock.unlock();
        }
    }

    public boolean delete(String doc) {
        writeLock.lock();
        try {
            Integer id = docToId.remove(doc);
            if (id == null) return false;
            idToDoc.remove(id);
            for (String w : words(doc)) {
                Set<Integer> s = index.get(w);
                s.remove(id);
                if (s.isEmpty()) index.remove(w);
            }
            return true;
        } finally {
            writeLock.unlock();
        }
    }

    public List<String> search(String word) {
        readLock.lock();
        try {
            Set<Integer> ids = index.getOrDefault(word.toLowerCase(), Set.of());
            return resolve(ids);                       // copy INSIDE the lock
        } finally {
            readLock.unlock();
        }
    }

    public List<String> advancedSearch(List<String> words, String operator) {
        readLock.lock();
        try {
            List<Set<Integer>> sets = new ArrayList<>();
            for (String w : words) sets.add(index.getOrDefault(w.toLowerCase(), Set.of()));

            Set<Integer> result = new HashSet<>();
            if (operator.equals("AND")) {
                if (sets.stream().anyMatch(Set::isEmpty)) return List.of();
                sets.sort(Comparator.comparingInt(Set::size));
                for (Integer id : sets.get(0)) {
                    boolean inAll = true;
                    for (int i = 1; i < sets.size() && inAll; i++) inAll = sets.get(i).contains(id);
                    if (inAll) result.add(id);
                }
            } else {                                   // "OR"
                for (Set<Integer> s : sets) result.addAll(s);
            }
            return resolve(result);
        } finally {
            readLock.unlock();
        }
    }

    private List<String> resolve(Collection<Integer> ids) {
        List<String> out = new ArrayList<>(ids.size());
        for (Integer id : ids) out.add(idToDoc.get(id));
        return out;
    }
}