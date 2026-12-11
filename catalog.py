"""Demo curriculum. Each pair includes an expected discussion and a follow-up."""
ROLES = {
    "Software Developer": ("abstraction", "stable interfaces and information hiding"),
    "Frontend Developer": ("browser rendering", "DOM, CSSOM, layout, and paint"),
    "Backend Developer": ("database transactions", "atomicity, consistency, isolation, and durability"),
    "Full Stack Developer": ("API contracts", "request validation, response schemas, and versioning"),
    "Data Analyst": ("SQL aggregation", "grouping, filtering, and aggregate functions"),
    "Data Scientist": ("model validation", "held-out data, cross-validation, and leakage"),
    "AI/ML Engineer": ("model drift", "baseline metrics, distribution shifts, and monitoring"),
    "Java Developer": ("Java collections", "List, Set, Map, and their contracts"),
    "Python Developer": ("Python iterators", "iter(), next(), and lazy consumption"),
    "Cybersecurity Analyst": ("least privilege", "scoped access, review, and accountability"),
}
LEVELS = ("Fresher", "Intermediate", "Experienced")
DIFFICULTIES = ("Easy", "Medium", "Hard")
KINDS = ("Technical", "HR", "Behavioral", "Coding")
LANGUAGES = ("C", "C++", "Java", "Python")

TECH = [
    ("Hash tables", "Explain how a hash table stores and finds keys.", "Map keys to buckets via hashing. Resolve collisions and explain average O(1) lookup."),
    ("Databases", "When would you add an index to a query column?", "Compare query plans and selectivity. Explain index storage and write overhead."),
    ("HTTP", "How would you design an idempotent API operation?", "Repeated requests have the same intended effect. Use a stable resource identifier or an idempotency key."),
    ("Testing", "What would you test before releasing a new endpoint?", "Cover success, invalid input, authorization, edge cases, and dependency failures."),
    ("Concurrency", "How can two workers accidentally overwrite each other's updates?", "Describe a lost update and use a transaction, version check, or atomic update."),
    ("Caching", "When can a cache return stale data?", "Consider TTL, invalidation on writes, and consistency requirements."),
    ("Git", "How would you review and integrate a teammate's branch?", "Inspect the diff, run tests, resolve conflicts, and follow the team's merge policy."),
    ("Debugging", "How would you diagnose an intermittent failure?", "Reproduce, gather logs and metrics, isolate hypotheses, and verify the fix."),
    ("Reliability", "When are retries safe?", "Retry transient errors with backoff and jitter. Consider idempotency and time budgets."),
    ("Observability", "How do logs, metrics, and traces complement one another?", "Logs explain events, metrics aggregate trends, and traces follow distributed requests."),
    ("Memory", "How does physical memory differ from virtual memory?", "Virtual addresses are mapped to physical frames by the OS and hardware."),
    ("Data modeling", "When would you normalize a database schema?", "Reduce redundancy and update anomalies. Balance query cost and integrity."),
    ("Networking", "What happens after a client resolves a hostname?", "The client opens a transport connection, negotiates TLS for HTTPS, and sends a request."),
    ("Privacy", "What controls would you apply to personal data?", "Minimize collection, restrict access, set retention, and enable deletion."),
    ("Architecture", "When is a modular monolith a practical choice?", "Keep deploys simple with explicit module boundaries. Split services when operational needs justify it."),
]
HR = [
    "Introduce yourself for this role", "Explain why this role interests you", "Describe a strength you bring",
    "Discuss a skill you are improving", "Explain what you want from your first 90 days",
    "Describe the kind of team you work well in", "Explain how you learn unfamiliar tools",
    "Describe how you handle feedback", "Explain how you prioritize your work",
    "Describe your career goals", "Discuss a project you are proud of",
    "Explain how you communicate a delay", "Describe how you collaborate remotely",
    "Explain how you would choose between two offers", "Share a question you would ask the interviewer",
]
BEHAVIOR = [
    "resolved a disagreement", "missed a deadline", "learned a new tool under pressure",
    "helped a teammate", "made a mistake", "handled vague requirements", "led a project",
    "received critical feedback", "changed your mind based on evidence", "managed multiple priorities",
    "improved a process", "explained a technical issue to a beginner", "adapted to a major change",
    "delivered with limited resources", "noticed and addressed a quality issue",
]
CODING = [
    ("Two sum", "Return the indices of two distinct integers in an array whose sum is a target. Return an empty result if absent.", "Track value-to-index in a hash map. Check the complement before inserting. O(n) time, O(n) space."),
    ("Palindrome", "Check if a string is a palindrome after ignoring non-ASCII-alphanumeric characters and case.", "Use two pointers and skip excluded characters. O(n) time, O(1) extra space."),
    ("Binary search", "Return the first index of a target in a sorted array with duplicates. Return -1 if absent.", "Find the lower bound with binary search and verify equality. O(log n) time, O(1) space."),
    ("Balanced brackets", "Check whether a string of parentheses, braces and square brackets is balanced.", "Use a stack of expected closing brackets. O(n) time, O(n) space."),
    ("Merge intervals", "Merge all overlapping closed intervals and return them in ascending order.", "Sort by start, then extend or append each interval. O(n log n) time, O(n) output space."),
    ("Linked lists", "Reverse a singly linked list and return its new head.", "Track previous, current, and next nodes while reversing links. O(n) time, O(1) space."),
    ("Stock profit", "Find the maximum profit with at most one buy followed by one sell. Return zero if no profit.", "Track the minimum price and maximum difference. O(n) time, O(1) space."),
    ("Array rotation", "Rotate an array right by k nonnegative steps in place.", "Reduce k modulo n for nonempty input and use three reversals. O(n) time, O(1) space."),
    ("Anagrams", "Group lowercase English strings that are anagrams of each other.", "Use a 26-count signature for each string. O(total characters + 26n) time and O(26n) signature space for n strings."),
    ("Tree depth", "Return the maximum depth of a binary tree, with depth zero for an empty tree.", "Use depth-first traversal. O(n) time, O(h) stack space for height h."),
    ("Grid traversal", "Count 4-connected islands in a rectangular binary matrix.", "Flood-fill each unvisited land cell. O(rows × cols) time and worst-case auxiliary space."),
    ("Top K", "Return the k most frequent integers, breaking ties by smaller integer first.", "Count frequencies and choose with a bounded heap. O(n + m log(k+1) + k log k) time for m distinct values."),
    ("Minimum coins", "Find the minimum coins needed for a nonnegative amount using unlimited positive denominations. Return -1 if impossible.", "Use bottom-up DP with an unreachable sentinel. O(amount × denominations) time, O(amount) space."),
    ("Longest substring", "Find the length of the longest substring without repeated characters.", "Use a sliding window with last-seen indices. O(n) time, O(min(n, alphabet size)) space."),
    ("Course prerequisites", "Given courses and prerequisite pairs, decide if all courses can be completed.", "Run topological sorting with indegrees. All courses must be visited. O(V+E) time, O(V+E) space."),
]
