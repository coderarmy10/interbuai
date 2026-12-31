"""Transparent English practice rubrics; concept indicators are not proof of correctness."""
import re

CRITERIA = ("Technical accuracy", "Relevance", "Completeness", "Communication clarity", "Problem-solving approach")

# Each concept has alternative English terms. Matching any alias counts once.
def item(sample, **groups):
    return sample, [(label.replace("_", " "), tuple(aliases.split("|"))) for label, aliases in groups.items()]

RUBRICS = {
    "abstraction": item(
        "Abstraction exposes essential behavior through a clear interface while hiding implementation details. For example, a user calls an ATM's withdraw operation without knowing how the bank verifies the account or updates its balance. This reduces coupling and lets implementation change independently.",
        essential_behavior="essential|necessary|important|relevant|what it does|functionality|features",
        hidden_implementation="hide implementation|hides implementation|hiding implementation|hide details|hides details|hiding details|implementation details|internal details|internal workings|complexity|information hiding|unnecessary details",
        interface="interface|abstract class|public method|api|operation|lets us|allows users",
        example="example|atm|car|vehicle|remote|coffee machine|shape|payment|withdraw|drive|function",
    ),
    "browser rendering": item("The browser parses HTML into a DOM and CSS into a CSSOM. It combines these into a render tree, computes layout, paints pixels and composites layers. A style change can trigger some of these steps again.",
        dom="dom|document object model", cssom="cssom|css object model|css", tree="render tree|rendering tree", layout="layout|reflow|position|size", paint="paint|raster|composite|compositing|pixels"),
    "database transactions": item("A transaction groups operations into a single logical unit. Atomicity means all succeed or all roll back; consistency preserves constraints; isolation controls concurrent visibility; durability preserves committed changes after failures. For example, debit and credit must commit together.",
        atomicity="atomicity|atomic|all or nothing|rollback|roll back", consistency="consistency|constraints|consistent", isolation="isolation|concurrent|concurrency", durability="durability|durable|persist|committed", example="example|transfer|debit|credit|commit"),
    "api contracts": item("An API contract defines supported methods and paths, request fields and validation, response schemas/status codes, and authentication requirements. Document it and version breaking changes so existing clients keep working.",
        request="request|input|payload", validation="validation|validate|schema", response="response|status code|output", compatibility="version|versioning|backward compatibility|breaking change", example="example|endpoint|get|post|openapi"),
    "sql aggregation": item("Aggregation summarizes rows with COUNT, SUM, AVG, MIN or MAX. GROUP BY defines the groups; WHERE filters input rows before grouping and HAVING filters aggregate results. For example, SELECT department, COUNT(*) FROM employees GROUP BY department.",
        aggregation="aggregate|aggregation|count|sum|avg|average|min|max", grouping="group by|grouping", row_filter="where|row filter", group_filter="having|filter groups", example="select|example|department"),
    "model validation": item("Evaluate a model on data not used to fit it. Use a validation split or cross-validation for tuning and keep a separate test set for final estimates. Choose relevant metrics and prevent data leakage by fitting preprocessing only within the training split.",
        held_out="held out|test set|validation set|unseen|holdout|split", cross_validation="cross validation|crossvalidation|k fold", leakage="leakage|leak|preprocessing", metrics="metric|accuracy|precision|recall|f1|rmse"),
    "model drift": item("Model drift means performance or input/output relationships change over time. Establish baseline metrics, monitor feature and prediction distributions, check fresh labeled outcomes, and investigate or retrain with representative data if needed.",
        changes="drift|change|shift", distributions="distribution|feature|concept", monitoring="monitor|monitoring|metrics|baseline", response="retrain|retraining|investigate|alert|fresh data"),
    "java collections": item("The Java Collections Framework provides List for ordered elements (including duplicates), Set for unique elements, and Map for key-value associations. Choose ArrayList, HashSet or HashMap based on ordering, lookup and usage needs.",
        list="list|arraylist|linkedlist", set="set|hashset|treeset|unique", map="map|hashmap|treemap|key value", contracts="duplicates|ordered|ordering|unique|lookup"),
    "python iterators": item("An iterator implements __iter__ and __next__. iter() creates or retrieves an iterator, next() retrieves the next item, and StopIteration signals exhaustion. Iterators can produce items lazily, for example with a generator, rather than storing every item at once.",
        iter="iter|__iter__", next="next|__next__", exhaustion="stopiteration|exhausted|exhaustion", lazy="lazy|lazily|generator|on demand|one at a time"),
    "least privilege": item("Give each user or service only the permissions needed for its task. Start with deny-by-default, assign scoped roles, review and revoke unnecessary access, and log access changes. For example, a reporting service needs read-only access, not administrator permissions.",
        minimum="minimum|least|only|necessary|limited", access="permission|permissions|access|role|roles", review="review|revoke|audit|log|logging", example="example|read only|admin|service"),
    "hash tables": item("A hash table applies a hash function to a key to choose a bucket or array index and stores the key-value pair there. On lookup it hashes the same key and checks matching keys. Collisions are handled using chaining or open addressing. Expected insertion and search are O(1) with a suitable hash function and controlled load factor; worst-case lookup can be O(n).",
        hashing="hash function|hashing|hashes|hash the key|hash code", storage="bucket|buckets|index|indices|slot|slots|key value|array",
        lookup="lookup|search|searching|find|retrieve|retrieval|matching key", collisions="collision|collisions|chaining|open addressing|probing",
        complexity="o(1)|constant time|load factor"),
    "databases": item("Add an index when a frequently used WHERE, JOIN or ORDER BY column benefits from faster lookup, especially when it is selective. Inspect EXPLAIN or the query plan and measure execution time before and after. Indexes use storage and slow writes because inserts and updates must maintain them.",
        lookup="where|join|order by|lookup|search|query|filter", selectivity="selectivity|selective|unique|frequent|frequently|high cardinality", verification="explain|query plan|execution plan|benchmark|measure|compare|verify",
        tradeoff="storage|disk|space|write overhead|slow writes|insert|update|maintenance"),
    "http": item("An idempotent operation has the same intended effect when an identical request is repeated. Use PUT with a stable resource ID or a unique idempotency key with POST. Check and record the key and operation result atomically; return the saved outcome on retry. Reject reusing a key with different input, and test concurrent retries.",
        same_effect="same effect|same intended effect|same result|no duplicate|without duplicate|not duplicate|prevent duplicate|repeated|repeating",
        stable_identity="idempotency key|idempotent key|unique key|resource id|resource identifier|put",
        persistence="store|saved|record|database|constraint|persist",
        safety="atomic|transaction|concurrent|retry|retries|duplicate|unique constraint|unique database constraint"),
    "testing": item("Test successful requests and malformed or boundary inputs. Check authentication and authorization, response schema and HTTP status codes, and dependency/database failure handling. Run unit and integration tests plus regression tests, and measure latency under representative load.",
        success="success|valid request|valid requests|valid and invalid requests|happy path|positive test|normal",
        validation="validation|invalid|malformed|edge case|edge cases|boundary",
        access="authentication|authorization|permissions|access control|unauthorized",
        response="status code|status codes|response|schema",
        reliability="unit|integration|regression|performance|load|dependency|error handling|failure|database"),
    "concurrency": item("A lost update occurs when both workers read the same value, compute separate updates, and the later write overwrites the earlier result. Use an atomic update, a transaction with appropriate isolation or locking, or an optimistic version check with retry.",
        race="race|lost update|overwrite|same value|same data|concurrent", locking="lock|locking|transaction|isolation|atomic|version check|optimistic", verification="retry|retries|test|verify|conflict"),
    "caching": item("A cache becomes stale when the underlying data changes but the saved copy remains. Use expiration/TTL, invalidate or refresh entries after writes, and choose a consistency policy that matches the application. Test updates, expiry and concurrent accesses.",
        stale="stale|outdated|old data|underlying data|changes", expiration="ttl|expiration|expiry|time to live", invalidation="invalidate|invalidation|refresh|update", consistency="consistency|concurrent|policy|trade off"),
    "git": item("Review the branch diff and intended changes, run tests and checks, resolve merge conflicts, then integrate using the team's approved merge or rebase policy. Review the resulting branch and communicate any issues.",
        review="review|diff|changes|pull request", tests="test|tests|checks|ci", conflicts="conflict|conflicts|resolve", integration="merge|rebase|branch|policy"),
    "debugging": item("Collect reproduction steps and relevant logs or metrics. Narrow the problem by testing one hypothesis at a time, compare failing and working cases, apply a targeted fix, and verify it with a regression test.",
        reproduce="reproduce|reproduction|replicate", evidence="log|logs|metric|metrics|trace|evidence", isolate="isolate|hypothesis|hypotheses|compare", verify="fix|verify|regression|test"),
    "reliability": item("Retry transient failures only when repeated attempts are safe. Use bounded exponential backoff with jitter, a retry limit and a time budget. Use idempotency for operations with side effects and avoid retrying permanent errors.",
        transient="transient|temporary|timeout|permanent", backoff="backoff|exponential|jitter", idempotency="idempotent|idempotency|side effect", limits="limit|bounded|budget|deadline"),
    "observability": item("Logs record individual events, metrics summarize numerical trends, and traces connect spans for a request across services. Correlating them helps identify both a failing component and its impact.",
        logs="logs|log|events", metrics="metrics|metric|trend|trends", traces="trace|traces|span|spans", correlation="correlate|correlating|request|distributed"),
    "memory": item("Physical memory consists of RAM frames. Virtual memory gives each process a logical address space, mapped to physical frames using page tables and hardware translation. It supports isolation and can use secondary storage for paging.",
        physical="physical|ram|frame|frames", virtual="virtual|address space|logical address", mapping="page table|page tables|mapped|translation|mmu", paging="paging|page fault|isolation|secondary storage"),
    "data modeling": item("Normalize a relational schema to reduce duplication and insertion, update and deletion anomalies. Split data by dependencies and connect tables with keys. Denormalize only when measured query needs justify the trade-off.",
        redundancy="redundancy|duplicate|duplication", anomalies="anomaly|anomalies|update|insertion|deletion", keys="key|keys|dependency|dependencies|tables", tradeoff="denormalize|performance|query|trade off"),
    "networking": item("After DNS resolution, the client opens the transport connection to the destination address, negotiates TLS for HTTPS as needed, and sends the HTTP request. The server sends a response. Connection details vary by HTTP version.",
        transport="tcp|quic|transport|connection", tls="tls|https|handshake", request="request|http", response="response|server"),
    "privacy": item("Collect only the data needed, restrict access by role, encrypt appropriately, and define retention and deletion. Review access and give users clear information and controls.",
        minimization="minimize|minimization|only|necessary", access="access|permission|role|encrypt|encryption", retention="retention|delete|deletion", transparency="consent|notice|control|audit"),
    "architecture": item("A modular monolith is useful when a team benefits from a single deployment and transaction boundary but needs clear internal module interfaces. Keep dependencies explicit, test modules, and split services only when independent scaling or deployment justifies operational complexity.",
        simplicity="single deploy|single deployment|monolith|simple", modules="module|modules|boundary|boundaries|interface", tradeoff="scaling|deployment|operational|complexity|microservices", verification="test|measure|dependency|dependencies"),
}
CODING_GROUPS = {
    "two sum": {"tracking":"hash map|hashmap|dictionary|unordered_map|map", "complement":"complement|target -|target minus|difference", "distinct":"indices|index|distinct|before inserting"},
    "palindrome": {"pointers":"two pointer|two pointers|left|right", "filter":"alphanumeric|isalnum|ascii|skip", "case":"case|lower|tolower|lowercase"},
    "binary search": {"search":"binary search|mid|middle", "first":"lower bound|lower_bound|first|leftmost", "absent":"-1|absent|not found"},
    "balanced brackets": {"stack":"stack|push|pop", "matching":"match|matching|closing|pair", "invalid":"empty|unbalanced|false|invalid"},
    "merge intervals": {"sort":"sort|sorted", "overlap":"overlap|end|extend|max", "output":"append|merge|result"},
    "linked lists": {"previous":"previous|prev", "current":"current|curr|head", "next":"next|reverse|link"},
    "stock profit": {"minimum":"minimum|min|lowest", "profit":"profit|difference|max", "order":"sell|buy|before|zero"},
    "array rotation": {"modulo":"modulo|%|remainder", "reverse":"reverse|reversal|swap", "edge":"empty|nonempty|length|size"},
    "anagrams": {"signature":"signature|count|frequency|sort", "group":"group|map|dictionary", "letters":"26|letter|character"},
    "tree depth": {"traversal":"dfs|depth first|recursion|bfs", "base":"empty|null|none|0", "depth":"max|depth|height|level"},
    "grid traversal": {"visit":"visited|mark|flood fill|dfs|bfs", "neighbors":"neighbor|neighbour|adjacent|four|4", "islands":"island|count|land"},
    "top k": {"frequency":"count|frequency|frequencies|counter", "heap":"heap|priority queue|sort", "ties":"tie|smaller|ascending"},
    "minimum coins": {"dp":"dp|dynamic programming|bottom up", "recurrence":"minimum|min|amount -|coin", "unreachable":"unreachable|infinity|inf|-1"},
    "longest substring": {"window":"sliding window|left|right", "seen":"last seen|set|map|dictionary", "length":"length|max|duplicate"},
    "course prerequisites": {"graph":"graph|adjacency", "ordering":"topological|indegree|in degree|dfs", "cycle":"cycle|visited|all courses"},
}
CODING_EXAMPLES = {
    "two sum":"For [2, 7, 11], target 9, store 2 at index 0. At index 1 the complement of 7 is 2, so return [0, 1]. Check duplicates and no-solution inputs.",
    "palindrome":"For 'A,b,a', compare lowercase letters from both ends, ignoring commas; return true. Return false on the first mismatch. Empty normalized strings are palindromes.",
    "binary search":"For [1, 2, 2, 4] and target 2, keep searching left whenever the midpoint value is at least 2; verify the final index is 1. Check an empty array.",
    "balanced brackets":"For '([])', push expected closers ')' and ']', then pop them when matched. Return true only if the stack is empty at the end. Reject a mismatch or unexpected closer.",
    "merge intervals":"For [[1,3],[2,4],[6,7]], merge the first two by extending the end to 4; return [[1,4],[6,7]]. Adjacent closed intervals sharing an endpoint overlap.",
    "linked lists":"For 1 -> 2 -> 3, save the next node before reversing each link. When current becomes null, previous points to 3 -> 2 -> 1. An empty list stays empty.",
    "stock profit":"For [7,1,5,3,6,4], the minimum so far becomes 1 and the best later difference becomes 5. Return 0 if prices only fall.",
    "array rotation":"For [1,2,3,4], k=1, reverse all to [4,3,2,1], then reverse the first item and remaining segment to get [4,1,2,3]. Check empty input before taking modulo.",
    "anagrams":"For ['eat','tea','bat'], eat and tea have the same character counts and form one group; bat forms another. The order of groups can be arbitrary.",
    "tree depth":"An empty node returns 0. Each nonempty node returns 1 plus the maximum depth of its children. A single-node tree therefore has depth 1.",
    "grid traversal":"For [[1,0],[1,1]], start flood-fill at the first land cell, mark connected land visited, and count one island. Do not connect diagonal-only neighbors.",
    "top k":"For [1,1,2,2,3] and k=2, count frequencies and select 1 and 2; break the tie by smaller integer first. Handle k=0 and clearly define valid k.",
    "minimum coins":"For denominations [1,3,4] and amount 6, initialize dp[0]=0 and others unreachable. For each amount use 1 + dp[amount-coin] where reachable; 3+3 gives the optimum 2.",
    "longest substring":"For 'abba', move the left boundary past the previous position of the second b, never backward. The longest distinct window has length 2.",
    "course prerequisites":"For prerequisite 0 before 1, visit course 0 then 1 using an indegree queue. If a cycle prevents visiting all courses, return false.",
}
HR_GROUPS = [
    ("role fit", "role|developer|engineer|analyst|skills"), ("specific evidence", "project|example|experience|course|learned"),
    ("motivation or result", "because|goal|improve|result|learn|interested"),
]
BEHAVIOR_GROUPS = [
    ("situation and task", "situation|project|team|deadline|task|responsible"),
    ("personal action", "i decided|i worked|i explained|i asked|i helped|i made|i learned|i organized|i created|i tested|i checked"),
    ("result or reflection", "result|outcome|improved|learned|resolved|completed|feedback|measured"),
]

def norm(text):
    return re.sub(r"[^a-z0-9+()/%=-]+", " ", text.lower()).strip()

def has_alias(text, aliases):
    for alias in aliases:
        term = norm(alias)
        suffix = r"(?:s|es)?" if re.search(r"[a-z]{3}$", term) and not term.endswith("s") else ""
        pattern = r"(?<![a-z0-9])" + re.escape(term) + suffix + r"(?![a-z0-9])"
        for found in re.finditer(pattern, text):
            # Avoid a few obvious explicitly negated claims; not full semantic parsing.
            before = text[max(0, found.start()-30):found.start()].strip()
            if not re.search(r"\b(?:not|never|no|without)(?:\s+(?:a|any|use|using|need|need to|have|having|support|supports|handle|handles)){0,2}$", before):
                return True
    return False

def reference_sample(topic, sample, kind, prompt=""):
    if kind == "Technical":
        return RUBRICS.get(topic.lower(), (sample, []))[0]
    if kind == "Coding":
        return sample + (" " + CODING_EXAMPLES[topic.lower()] if topic.lower() in CODING_EXAMPLES else "")
    if kind == "Behavioral":
        return "Example structure: During a fictional team project, describe the specific challenge and your responsibility. Explain the action you took, why you chose it, and the observable outcome. Finish with what you learned or would do differently. Adapt the details to the question."
    if kind == "HR":
        return "Answer the specific question directly. Explain your motivation or approach, connect it to the role, and give a brief relevant example or outcome from a fictional practice project. Do not invent accomplishments in a real interview."
    return sample

def assess(question, answer, kind, skipped=False, curated=True):
    topic = question["topic"].lower()
    sample = reference_sample(topic, question["sample"], kind) if curated and kind != "Coding" else question["sample"]
    if curated and kind == "Technical" and topic in RUBRICS:
        groups = RUBRICS[topic][1]
    elif curated and kind == "Coding" and topic in CODING_GROUPS:
        groups = [(label.replace("_", " "), tuple(aliases.split("|"))) for label, aliases in CODING_GROUPS[topic].items()]
    elif kind == "HR":
        groups = [(label, tuple(aliases.split("|"))) for label, aliases in HR_GROUPS]
    elif kind == "Behavioral":
        groups = [(label, tuple(aliases.split("|"))) for label, aliases in BEHAVIOR_GROUPS]
    else:
        # Legacy/custom questions have no authored concept rubric.
        terms = list(dict.fromkeys(re.findall(r"[a-z]{5,}", norm(question["sample"]))))
        stop = {"explain", "example", "discuss", "would", "using", "should", "these", "their", "about", "which", "there", "answer", "think", "before", "after"}
        groups = [(term, (term,)) for term in terms if term not in stop][:8]
    normalized = norm(answer)
    words = re.findall(r"[a-z]+", normalized)
    unique = len(set(words))
    matched = [label for label, aliases in groups if has_alias(normalized, aliases)]
    missing = [label for label, _ in groups if label not in matched]
    coverage = len(matched) / max(1, len(groups))
    reason = bool(re.search(r"\b(?:because|so that|therefore|when|by|to|if|since|why|example|for instance|means|allows|prevents)\b", normalized))
    example = bool(re.search(r"\b(?:example|for instance|such as|e g|test|tests|edge case|measure|benchmark)\b", normalized))
    # Short valid answers can score well; pure lists or repeated words cannot max out.
    # All five scores are heuristic indicators, never semantic correctness judgments.
    detail = min(1, unique/16)
    explanation = min(1, 0.35 + 0.4*reason + 0.25*example) if unique >= 6 else 0.2
    scores = [10*coverage, 10*coverage*(0.65+0.35*detail),
              10*(0.8*coverage+0.2*detail), 10*(0.65*detail+0.35*explanation)*min(1, coverage*2),
              10*(0.65*coverage+0.35*explanation)*min(1, coverage*2)]
    if not curated or (topic not in RUBRICS and kind == "Technical"):
        scores = [min(6, score) for score in scores]
    if skipped or not words:
        scores = [0]*5
    if unique < 6 or len(words) > 3*max(1, unique):
        scores = [min(4, score) for score in scores]
    # Bare keywords are not evidence of a full explanation.
    if kind != "Coding" and not reason and not re.search(r"[.!?]", answer) and unique < 20:
        scores = [min(6, score) for score in scores]
    strengths = ["Concept indicators detected: " + ", ".join(matched) + "."] if matched else ["No rubric concepts detected; this does not prove the answer is incorrect."]
    weaknesses = ["Not detected: " + ", ".join(missing) + "."] if missing else ["All listed concepts were detected; correctness still needs human checking."]
    if skipped:
        strengths, weaknesses = ["No answer submitted."], ["Question skipped."]
    suggestions = ["Explain " + ", ".join(missing[:2]) + " in your own words and add a concrete example."] if missing else ["Explain why your approach works, and verify it with a specific example or edge case."]
    complexity = "Not applicable."
    if kind == "Coding":
        match = re.search(r"O\([^\n]+?\.(?: |$)", question["sample"])
        complexity = match.group(0).strip() if match else "Discuss time and auxiliary space; code was not executed."
    return {"criteria": dict(zip(CRITERIA, (round(s,1) for s in scores))),
            "strengths": strengths, "weaknesses": weaknesses, "suggestions": suggestions,
            "sample": sample, "concepts": ", ".join(label for label,_ in groups) or question["hint"],
            "complexity": complexity,
            "rubric_version": 5}
