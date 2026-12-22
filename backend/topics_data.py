"""
Pre-seeded 31 Comprehensive Structured Topics with Full AI Summaries
Organized with:
- [Topic Name] — Full AI Summary
- Core Concepts (3-5 points)
- Worked Examples (worked examples & practical use cases)
- Common Mistakes (pitfalls to avoid)
"""

LIBRARY_TOPICS_30 = [
    # ── Database Management Systems ──────────────────────────────────────────
    {
        "subject": "Database Management Systems",
        "topic": "SQL Joins",
        "summary": (
            "SQL Joins — Full AI Summary\n\n"
            "Core Concepts\n"
            "• SQL Joins combine rows from two or more tables based on a related common column.\n"
            "• INNER JOIN returns only matching rows present in both tables.\n"
            "• LEFT JOIN (LEFT OUTER JOIN) returns all left-table rows plus matched right-table rows (NULLs when no match).\n"
            "• RIGHT JOIN returns all right-table rows plus matched left-table rows.\n"
            "• FULL OUTER JOIN returns all rows from both tables, filling NULLs where no match exists.\n"
            "• CROSS JOIN produces a Cartesian product (M × N rows).\n\n"
            "Worked Examples\n"
            "• Example: SELECT Orders.id, Customers.name FROM Orders INNER JOIN Customers ON Orders.customer_id = Customers.id;\n"
            "• Use Case: Generating invoice reports where customers with zero orders still appear via LEFT JOIN Customers ON Orders.\n\n"
            "Common Mistakes\n"
            "• Using INNER JOIN instead of LEFT JOIN, accidentally dropping inactive users or zero-order customers from reports.\n"
            "• Forgetting the ON join condition, causing unintentional multi-million row Cartesian products."
        ),
    },
    {
        "subject": "Database Management Systems",
        "topic": "Normalization",
        "summary": (
            "Normalization — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Normalization organizes database schemas to eliminate redundancy and prevent insertion, update, and deletion anomalies.\n"
            "• 1NF (First Normal Form): Requires atomic (indivisible) attribute values and unique records with a primary key.\n"
            "• 2NF: Must be in 1NF and have NO partial dependencies (every non-key column fully depends on the whole composite primary key).\n"
            "• 3NF: Must be in 2NF and have NO transitive dependencies (non-key columns must not depend on other non-key columns).\n"
            "• BCNF: Stricter form of 3NF where for every functional dependency X -> Y, X must be a super key.\n\n"
            "Worked Examples\n"
            "• Example: Splitting a single table StudentCourse(student_id, student_name, course_id, course_title) into Students(student_id, student_name), Courses(course_id, course_title), and Enrollments(student_id, course_id).\n"
            "• Use Case: E-commerce inventory systems where updating product prices in one record updates all orders without anomalies.\n\n"
            "Common Mistakes\n"
            "• Over-normalizing high-throughput read systems (OLAP/analytics), leading to excessive slow multi-table JOIN operations."
        ),
    },
    {
        "subject": "Database Management Systems",
        "topic": "ER Model",
        "summary": (
            "ER Model — Full AI Summary\n\n"
            "Core Concepts\n"
            "• The Entity-Relationship (ER) model is a conceptual framework representing real-world objects and their associations.\n"
            "• Entities: Concrete or abstract objects distinguishable from other objects (e.g., Student, Course).\n"
            "• Attributes: Properties of entities (Simple, Composite, Multi-valued, Derived, Key attributes).\n"
            "• Relationships & Cardinality: Links between entities expressing 1:1, 1:N, or N:M numerical constraints.\n"
            "• Weak Entity: An entity that cannot be uniquely identified by its own attributes and depends on an owner entity via an identifying relationship.\n\n"
            "Worked Examples\n"
            "• Example: University DB: Department (1) -- offers --> Course (N); Student (N) -- enrolls --> Course (M).\n"
            "• Use Case: High-level database schema design before writing any DDL or SQL migration scripts.\n\n"
            "Common Mistakes\n"
            "• Treating multi-valued attributes as single atomic columns or failing to map N:M relationships into junction tables."
        ),
    },
    {
        "subject": "Database Management Systems",
        "topic": "Transactions & ACID",
        "summary": (
            "Transactions & ACID — Full AI Summary\n\n"
            "Core Concepts\n"
            "• A Transaction is a single logical unit of database work containing one or more read/write operations.\n"
            "• Atomicity: Entire transaction completes successfully or rolls back completely (\"all-or-nothing\").\n"
            "• Consistency: Database transitions from one valid state to another, satisfying all schema integrity constraints.\n"
            "• Isolation: Concurrent transactions execute without mutual interference (Levels: Read Uncommitted, Read Committed, Repeatable Read, Serializable).\n"
            "• Durability: Committed updates persist permanently on non-volatile storage even across power cuts and crashes.\n\n"
            "Worked Examples\n"
            "• Example: Bank Transfer: BEGIN; UPDATE Acc SET bal=bal-500 WHERE id=1; UPDATE Acc SET bal=bal+500 WHERE id=2; COMMIT;\n"
            "• Use Case: Airline seat reservation and financial payment processing pipelines.\n\n"
            "Common Mistakes\n"
            "• Failing to execute ROLLBACK inside application exception handlers, leaving database connections in locked or dirty states."
        ),
    },
    {
        "subject": "Database Management Systems",
        "topic": "Indexing & B-Trees",
        "summary": (
            "Indexing & B-Trees — Full AI Summary\n\n"
            "Core Concepts\n"
            "• An Index is an auxiliary data structure that drastically speeds up data retrieval from O(N) scans to O(log N) lookups.\n"
            "• B-Tree / B+Tree: Self-balancing search trees optimized for block storage; B+Trees store all records in linked leaf nodes for fast range scans.\n"
            "• Clustered Index: Determines the physical order of table rows on disk (only 1 per table, typically Primary Key).\n"
            "• Non-Clustered Index: A separate structure holding sorted index keys and row pointers back to the base table.\n"
            "• Composite Index: Multi-column index operating under the Leftmost Prefix rule.\n\n"
            "Worked Examples\n"
            "• Example: CREATE INDEX idx_user_email ON Users(email); enables instant login lookups.\n"
            "• Use Case: Fast date-range queries: WHERE created_at BETWEEN \"2026-01-01\" AND \"2026-02-01\".\n\n"
            "Common Mistakes\n"
            "• Adding indexes to every column indiscriminately, severely slowing down INSERT, UPDATE, and DELETE operations."
        ),
    },
    {
        "subject": "Database Management Systems",
        "topic": "DBMS Keys",
        "summary": (
            "DBMS Keys — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Keys uniquely identify rows and establish relational integrity between tables in a relational database.\n"
            "• Super Key: Any set of attributes that uniquely identifies a row in a relation.\n"
            "• Candidate Key: A minimal super key with no redundant attributes.\n"
            "• Primary Key: The chosen candidate key that uniquely identifies each record; cannot contain NULLs and is immutable.\n"
            "• Foreign Key: A column in a child table referencing the primary key of a parent table, enforcing referential integrity.\n"
            "• Composite Key: A primary key composed of two or more columns combined together.\n\n"
            "Worked Examples\n"
            "• Example: In Enrollment(student_id, course_id, grade), (student_id, course_id) forms a composite primary key.\n"
            "• Use Case: Cascading foreign key deletes (ON DELETE CASCADE) to clean up orphaned child records.\n\n"
            "Common Mistakes\n"
            "• Using mutable user inputs like emails or phone numbers as primary keys instead of stable surrogate auto-increment / UUID keys."
        ),
    },

    # ── Operating Systems ─────────────────────────────────────────────────
    {
        "subject": "Operating Systems",
        "topic": "Deadlock",
        "summary": (
            "Deadlock — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Deadlock is a permanent stall condition where a set of processes are blocked because each holds a resource and waits for another held by another process in the set.\n"
            "• Four Coffman Conditions (All 4 must hold simultaneously):\n"
            "  1. Mutual Exclusion: Resources cannot be shared at the same time.\n"
            "  2. Hold and Wait: A process holds resources while requesting new ones.\n"
            "  3. No Preemption: Resources cannot be forcibly taken from a process.\n"
            "  4. Circular Wait: A closed chain of processes exists where each waits for the next.\n"
            "• Deadlock Handling: Prevention (break 1 condition), Avoidance (Banker's Algorithm), Detection & Recovery (kill process or preempt).\n\n"
            "Worked Examples\n"
            "• Example: Process 1 holds Lock A and asks for Lock B; Process 2 holds Lock B and asks for Lock A. Neither can advance.\n"
            "• Use Case: Operating system Resource Allocation Graph (RAG) cycle detection algorithms.\n\n"
            "Common Mistakes\n"
            "• Confusing Deadlock with Starvation: in starvation, a process waits indefinitely due to low priority, but the system overall makes forward progress."
        ),
    },
    {
        "subject": "Operating Systems",
        "topic": "Process Scheduling",
        "summary": (
            "Process Scheduling — Full AI Summary\n\n"
            "Core Concepts\n"
            "• CPU Scheduling decides which ready process is allocated the CPU to optimize CPU utilization, throughput, and latency.\n"
            "• FCFS (First-Come First-Served): Simple non-preemptive queue; suffers from Convoy Effect (short jobs stuck behind long jobs).\n"
            "• SJF (Shortest Job First): Provably optimal minimum average waiting time; requires knowing future burst times.\n"
            "• Round Robin (RR): Preemptive scheduling with a fixed time quantum q; ideal for interactive time-sharing systems.\n"
            "• Priority Scheduling: Allocates CPU by priority level; prevents starvation using Aging (gradually increasing waiting process priority).\n"
            "• Multilevel Feedback Queue (MLFQ): Dynamically shifts process priority based on CPU usage history.\n\n"
            "Worked Examples\n"
            "• Example: Given bursts P1=10, P2=2, P3=2: SJF order P2->P3->P1 yields avg wait time 2.0ms vs FCFS 7.33ms.\n"
            "• Use Case: OS kernel scheduling high-priority UI rendering threads ahead of background disk indexing.\n\n"
            "Common Mistakes\n"
            "• Setting Round Robin time quantum too small (excessive context switch CPU overhead) or too large (degenerates into FCFS)."
        ),
    },
    {
        "subject": "Operating Systems",
        "topic": "Paging & Segmentation",
        "summary": (
            "Paging & Segmentation — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Paging: Non-contiguous memory allocation dividing physical RAM into fixed-size Frames and logical memory into same-sized Pages. Eliminates external fragmentation; has small internal fragmentation.\n"
            "• Page Table: Maps Virtual Page Numbers (VPN) to Physical Frame Numbers (PFN).\n"
            "• TLB (Translation Lookaside Buffer): High-speed hardware cache accelerating page table lookups.\n"
            "• Segmentation: Divides virtual memory into variable-sized logical units (Code, Stack, Heap, Data). Has external fragmentation; no internal fragmentation.\n"
            "• Segmented Paging: Combines both by paging within logical segments.\n\n"
            "Worked Examples\n"
            "• Example: In 32-bit virtual memory with 4KB pages (2^12 bytes): top 20 bits = Page Number, bottom 12 bits = Page Offset.\n"
            "• Use Case: Virtual memory management enabling programs larger than physical RAM to execute seamlessly.\n\n"
            "Common Mistakes\n"
            "• Believing page size and frame size can differ — they must always be strictly identical in hardware architecture."
        ),
    },
    {
        "subject": "Operating Systems",
        "topic": "Threads & Concurrency",
        "summary": (
            "Threads & Concurrency — Full AI Summary\n\n"
            "Core Concepts\n"
            "• A Thread is the smallest unit of CPU execution (\"lightweight process\"), sharing the code, data, and heap of its parent process but having its own PC, registers, and stack.\n"
            "• Concurrency vs. Parallelism: Concurrency manages multiple tasks simultaneously (interleaved); Parallelism executes multiple tasks at the exact same instant on multiple CPU cores.\n"
            "• Race Condition: Bug where output depends on non-deterministic thread execution timing.\n"
            "• Critical Section: Code section accessing shared resources that requires Mutual Exclusion.\n"
            "• Synchronization Tools: Mutex (binary lock), Semaphores (counting/binary), Condition Variables.\n\n"
            "Worked Examples\n"
            "• Example: Web servers spawning worker threads from a thread pool to process incoming HTTP requests concurrently.\n"
            "• Use Case: Asynchronous background file download while keeping user interface smooth and responsive.\n\n"
            "Common Mistakes\n"
            "• Forgetting to unlock a mutex inside an error or return branch, causing permanent deadlocks."
        ),
    },
    {
        "subject": "Operating Systems",
        "topic": "Operating Systems Basics",
        "summary": (
            "Operating Systems Basics — Full AI Summary\n\n"
            "Core Concepts\n"
            "• An Operating System (OS) is system software that acts as an interface between computer hardware and user applications.\n"
            "• Five Core Functions: Process Management, Memory Management, File System Management, I/O Device Management, and Security.\n"
            "• Dual-Mode Operation: User Mode (restricted CPU instructions) vs. Kernel Mode (privileged hardware access).\n"
            "• System Calls: The programmatic interface for user programs to request kernel services (e.g., open, fork, read, write).\n"
            "• Kernel Architectures: Monolithic (Linux - all drivers in kernel space) vs. Microkernel (Mach/QNX - minimal core in kernel space).\n\n"
            "Worked Examples\n"
            "• Example: When Python calls open(\"file.txt\"), a software interrupt/trap triggers a context switch to kernel mode to verify disk permissions.\n"
            "• Use Case: Device driver abstraction allowing software to communicate with storage devices without knowing hardware chip details.\n\n"
            "Common Mistakes\n"
            "• Confusing the OS kernel with the graphical user desktop shell — the GUI desktop is just a user-space application."
        ),
    },

    # ── Data Structures & Algorithms ──────────────────────────────────────
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Arrays & Linked Lists",
        "summary": (
            "Arrays & Linked Lists — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Array: Contiguous memory storage providing O(1) random index access via base address arithmetic, but O(N) insertion/deletion in the middle. Cache-friendly.\n"
            "• Linked List: Nodes composed of data and pointers scattered across memory. O(1) insertion/deletion at a known node pointer, but O(N) sequential traversal. Not cache-friendly.\n"
            "• Singly Linked List: Node(val, next); Doubly Linked List: Node(prev, val, next); Circular: Tail links back to Head.\n"
            "• Dynamic Array: Automatically resizes (usually doubling capacity) with amortized O(1) append.\n\n"
            "Worked Examples\n"
            "• Example: Implementing an LRU Cache using a Doubly Linked List for O(1) node movement + Hash Map for O(1) lookup.\n"
            "• Use Case: Arrays for mathematical matrix math; Linked Lists for browser history (forward/back navigation).\n\n"
            "Common Mistakes\n"
            "• Losing head pointer references during linked list pointer manipulation, leading to memory leaks and broken chains."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Stacks & Queues",
        "summary": (
            "Stacks & Queues — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Stack (LIFO - Last In First Out): Operations are push(x) O(1), pop() O(1), peek() O(1).\n"
            "  - Applications: Function call stacks, Parentheses balancing, Expression evaluation (Infix/Postfix), Monotonic stacks.\n"
            "• Queue (FIFO - First In First Out): Operations are enqueue(x) O(1), dequeue() O(1).\n"
            "  - Variations: Circular Queue, Deque (Double-Ended Queue), Priority Queue (Min/Max Heap).\n\n"
            "Worked Examples\n"
            "• Example: Validating balanced brackets \"{[()]}\" by pushing open brackets onto a stack and checking matching pops on closing brackets.\n"
            "• Use Case: Breadth-First Search queue exploration and printer job spooling.\n\n"
            "Common Mistakes\n"
            "• Calling pop() or dequeue() on an empty structure without underflow checks, causing runtime crashes."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Binary Trees & BST",
        "summary": (
            "Binary Trees & BST — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Binary Tree: Hierarchical tree data structure where every node has at most two children (left and right).\n"
            "• Binary Search Tree (BST) Property: For every node, all keys in the left subtree are smaller, and all keys in the right subtree are larger.\n"
            "• Traversals: Inorder (Left, Root, Right -> sorted order in BST), Preorder (Root, Left, Right), Postorder (Left, Right, Root), Level-Order (BFS).\n"
            "• Time Complexity: Search, Insert, Delete are O(log N) average for balanced trees, O(N) worst case for skewed trees.\n"
            "• Self-Balancing Trees: AVL Trees and Red-Black Trees guarantee O(log N) worst-case performance.\n\n"
            "Worked Examples\n"
            "• Example: Lowest Common Ancestor (LCA) in BST: if both targets < root, move left; if both > root, move right; else root is LCA.\n"
            "• Use Case: Database B-Tree indexes and compiler Abstract Syntax Trees (AST).\n\n"
            "Common Mistakes\n"
            "• Inserting pre-sorted elements into an un-balanced BST, degenerating the tree into a linked list with O(N) operations."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Graphs (BFS & DFS)",
        "summary": (
            "Graphs (BFS & DFS) — Full AI Summary\n\n"
            "Core Concepts\n"
            "• A Graph G = (V, E) consists of a set of Vertices and Edges (Directed/Undirected, Weighted/Unweighted).\n"
            "• Representations: Adjacency List (space O(V + E), efficient for sparse graphs) vs. Adjacency Matrix (space O(V^2), fast edge check).\n"
            "• BFS (Breadth-First Search): Explores level-by-level using a Queue. Finds shortest path in unweighted graphs. Time: O(V + E).\n"
            "• DFS (Depth-First Search): Explores as deep as possible using a Stack/Recursion. Solves cycle detection, topological sorting. Time: O(V + E).\n"
            "• Shortest Paths: Dijkstra (O((V+E) log V) with min-heap), Bellman-Ford (O(V*E) handles negative edges).\n\n"
            "Worked Examples\n"
            "• Example: Topological sorting of build tasks using DFS and node coloring (White/Gray/Black) to detect dependency cycles.\n"
            "• Use Case: Social network friend recommendations (degrees of separation) and GPS route finding.\n\n"
            "Common Mistakes\n"
            "• Forgetting to mark nodes as visited before adding to the BFS queue, causing exponential duplicate work and infinite loops in cyclic graphs."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Sorting Algorithms",
        "summary": (
            "Sorting Algorithms — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Comparison Sorts:\n"
            "  - Bubble / Selection / Insertion Sort: O(N^2) time. Insertion sort is O(N) for nearly sorted data.\n"
            "  - Merge Sort: O(N log N) all cases, Stable, Divide & Conquer, requires O(N) extra space.\n"
            "  - Quick Sort: O(N log N) average, O(N^2) worst case, In-place, Cache-efficient.\n"
            "  - Heap Sort: O(N log N) all cases, In-place, Not stable.\n"
            "• Non-Comparison Sorts: Counting Sort and Radix Sort achieve O(N + K) linear time for bounded integers.\n\n"
            "Worked Examples\n"
            "• Example: QuickSelect algorithm finding the K-th smallest/largest element in an array in O(N) average time.\n"
            "• Use Case: Modern standard libraries (Python Timsort combines Merge Sort & Insertion Sort; C++ std::sort uses Introsort).\n\n"
            "Common Mistakes\n"
            "• Choosing Quicksort with fixed first-element pivot on already sorted data, degrading performance to O(N^2)."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Dynamic Programming",
        "summary": (
            "Dynamic Programming — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Dynamic Programming (DP) solves optimization problems by breaking them into overlapping subproblems and storing computed results.\n"
            "• Two Necessary Conditions:\n"
            "  1. Optimal Substructure: Optimal solution to the problem incorporates optimal solutions to its subproblems.\n"
            "  2. Overlapping Subproblems: The same subproblems are evaluated repeatedly.\n"
            "• Top-Down (Memoization): Recursive approach augmented with a cache (array or hash map).\n"
            "• Bottom-Up (Tabulation): Iterative approach building up solutions from base cases, allowing space optimization.\n"
            "• Classic Patterns: 0/1 Knapsack, Longest Common Subsequence (LCS), Longest Increasing Subsequence (LIS), Matrix Chain Multiplication, Coin Change.\n\n"
            "Worked Examples\n"
            "• Example: 0/1 Knapsack: dp[w] = max(dp[w], val[i] + dp[w - wt[i]]) iterating backwards over capacity to prevent reuse.\n"
            "• Use Case: DNA sequence alignment (Needleman-Wunsch algorithm), diff tools, text autocorrect edit distance.\n\n"
            "Common Mistakes\n"
            "• Iterating forwards instead of backwards in 1D array 0/1 Knapsack, accidentally turning it into Unbounded Knapsack."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Recursion",
        "summary": (
            "Recursion — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Recursion is a programming technique where a function solves a problem by calling itself with smaller sub-inputs.\n"
            "• Anatomy of Recursion:\n"
            "  1. Base Case: The explicit stopping condition that returns directly without further recursion.\n"
            "  2. Recursive Case: The logic that breaks the problem down and calls the function with smaller parameters.\n"
            "• Call Stack: Every recursive call allocates a stack frame storing parameters, local variables, and return address.\n"
            "• Tail Recursion: When the recursive call is the final statement in the function; can be optimized by compilers into a loop.\n\n"
            "Worked Examples\n"
            "• Example: Tower of Hanoi: moving N disks from Source to Target via Auxiliary in 2^N - 1 recursive moves.\n"
            "• Use Case: Tree traversals, Divide & Conquer algorithms (Merge Sort), nested JSON object parsing.\n\n"
            "Common Mistakes\n"
            "• Missing or incorrect base cases, resulting in infinite recursion and StackOverflowError."
        ),
    },
    {
        "subject": "Data Structures & Algorithms",
        "topic": "Searching Algorithms",
        "summary": (
            "Searching Algorithms — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Linear Search: Scans every item sequentially in O(N) time; works on unsorted collections.\n"
            "• Binary Search: Evaluates sorted collections in O(log N) time by repeatedly halving the search interval.\n"
            "• Ternary Search: Divides interval into 3 parts; useful for finding peaks in unimodal functions.\n"
            "• Hashing: Provides O(1) average lookup using hash tables; resolves collisions via Chaining or Open Addressing.\n\n"
            "Worked Examples\n"
            "• Example: Finding lower bound index in sorted array: mid = low + (high - low) // 2.\n"
            "• Use Case: Database primary key index seeks and fast dictionary lookups.\n\n"
            "Common Mistakes\n"
            "• Integer overflow bug: calculating midpoint using (low + high) // 2 instead of low + (high - low) // 2."
        ),
    },

    # ── Python ────────────────────────────────────────────────────────────
    {
        "subject": "Python",
        "topic": "Python Functions & Scope",
        "summary": (
            "Python Functions & Scope — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Functions are first-class citizens in Python, defined using def (or anonymous lambda expressions).\n"
            "• Arguments: Positional, Named/Keyword, Default values, *args (variable positional tuple), **kwargs (keyword dictionary).\n"
            "• LEGB Scope Rule: Variable lookup order is Local -> Enclosing (nonlocal) -> Global -> Built-in.\n"
            "• Decorators: Higher-order functions that wrap another function to extend its behavior without modifying its source code.\n"
            "• Generators: Functions yielding values lazily using yield, providing memory-efficient stream processing.\n\n"
            "Worked Examples\n"
            "• Example: Logging decorator:\n  def timer(fn):\n      def wrapper(*args, **kwargs):\n          start = time.time()\n          res = fn(*args, **kwargs)\n          print(f\"{fn.__name__} took {time.time()-start:.3f}s\")\n          return res\n      return wrapper\n"
            "• Use Case: Authentication decorators in FastAPI/Flask routes and @functools.lru_cache memoization.\n\n"
            "Common Mistakes\n"
            "• Using mutable default arguments (e.g., def add_item(item, list=[])): the list object is created once at definition and shared across all calls."
        ),
    },
    {
        "subject": "Python",
        "topic": "OOP in Python",
        "summary": (
            "OOP in Python — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Classes & Instances: Classes are templates; instances are concrete objects initialized with __init__(self).\n"
            "• Four Pillars: Encapsulation (public, _protected, __private name mangling), Inheritance, Polymorphism, Abstraction (abc module).\n"
            "• Dunder / Magic Methods: Operator overloading (__str__, __repr__, __len__, __eq__, __getitem__, __call__).\n"
            "• Method Types: Instance methods (self), Class methods (@classmethod, cls), Static methods (@staticmethod).\n"
            "• Multiple Inheritance: Resolved using the C3 Linearization Method Resolution Order (MRO) accessed via Class.__mro__.\n\n"
            "Worked Examples\n"
            "• Example: Custom Vector class implementing 2D vector addition: def __add__(self, other): return Vector(self.x + other.x, self.y + other.y).\n"
            "• Use Case: Django / SQLAlchemy ORM models mapping Python classes to SQL tables.\n\n"
            "Common Mistakes\n"
            "• Defining mutable variables directly in the class body instead of inside __init__, causing accidental shared state across all class instances."
        ),
    },
    {
        "subject": "Python",
        "topic": "Exception Handling",
        "summary": (
            "Exception Handling — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Structured Error Handling: Managed using try, except, else, and finally blocks.\n"
            "• try: Wraps code that might raise exceptions.\n"
            "• except SpecificError as e: Catches and resolves specific exception types.\n"
            "• else: Executes ONLY when NO exception was raised in the try block.\n"
            "• finally: Always executes regardless of errors (ideal for closing network connections and file descriptors).\n"
            "• Context Managers: with statements utilizing __enter__ and __exit__ for automated resource cleanup.\n\n"
            "Worked Examples\n"
            "• Example:\n  try:\n      data = json.loads(payload)\n  except json.JSONDecodeError:\n      logger.error(\"Invalid JSON\")\n  else:\n      process_payload(data)\n  finally:\n      cleanup_temp_files()\n"
            "• Use Case: Database connection rollbacks and resilient API network call retries with exponential backoff.\n\n"
            "Common Mistakes\n"
            "• Using bare except: or catching generic Exception without logging, silently masking critical syntax errors and KeyboardInterrupt."
        ),
    },
    {
        "subject": "Python",
        "topic": "File Handling",
        "summary": (
            "File Handling — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Built-in open(file_path, mode, encoding=\"utf-8\") handles file I/O operations.\n"
            "• Modes: 'r' (read), 'w' (write/truncate), 'a' (append), 'r+' (read/write), 'b' (binary mode for images/audio).\n"
            "• Context Manager: with open(...) as f: guarantees immediate file closure even when unhandled exceptions occur.\n"
            "• Reading Strategies: f.read() (whole file), f.readline() (single line), for line in f: (memory-efficient streaming iteration).\n"
            "• Serialization Libraries: json for JSON data, csv for spreadsheets, pickle for binary Python objects.\n\n"
            "Worked Examples\n"
            "• Example: Processing massive 10GB log files line-by-line without overloading RAM:\n  with open(\"app.log\", \"r\", encoding=\"utf-8\") as f:\n      for line in f:\n          if \"CRITICAL\" in line:\n              alert_admin(line)\n"
            "• Use Case: Reading JSON configuration settings and streaming large datasets into data pipelines.\n\n"
            "Common Mistakes\n"
            "• Forgetting to specify encoding=\"utf-8\" on Windows, resulting in UnicodeDecodeError on non-ASCII characters."
        ),
    },

    # ── Java ──────────────────────────────────────────────────────────────
    {
        "subject": "Java",
        "topic": "Java Basics",
        "summary": (
            "Java Basics — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Platform Independence: Java source code compiles to Bytecode (.class) executed on any platform by the Java Virtual Machine (JVM).\n"
            "• Main Entry Point: public static void main(String[] args).\n"
            "• Primitive vs Reference Types: Primitives (int, double, boolean, char) stored directly on stack; Reference types (Objects, Arrays, Strings) stored on heap.\n"
            "• Pass-By-Value: Java is strictly pass-by-value (for objects, the memory reference copy is passed by value).\n"
            "• Access Modifiers: public, protected, default (package-private), private.\n"
            "• Memory Management: Automatic Garbage Collection (GC) sweeps unreachable heap objects.\n\n"
            "Worked Examples\n"
            "• Example: String immutability: String s = \"Hello\"; s.concat(\" World\"); System.out.println(s); prints \"Hello\" because Strings cannot be altered in-place.\n"
            "• Use Case: Spring Boot enterprise backend microservices and Android mobile applications.\n\n"
            "Common Mistakes\n"
            "• Comparing Strings with == (compares memory addresses) instead of .equals() (compares text content)."
        ),
    },
    {
        "subject": "Java",
        "topic": "Inheritance & Polymorphism",
        "summary": (
            "Inheritance & Polymorphism — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Inheritance: Code reuse where subclasses derive properties and methods from a superclass using extends. Java supports single class inheritance and multiple interface implementation (implements).\n"
            "• Method Overloading: Same method name with different parameter signatures in the same class (Compile-time / Static Polymorphism).\n"
            "• Method Overriding: Subclass provides a specific implementation of a superclass method annotated with @Override (Runtime / Dynamic Polymorphism).\n"
            "• Dynamic Method Dispatch: The method to execute is resolved at runtime based on the actual object type, not the variable reference type.\n"
            "• Keywords: super (parent class), this (current instance), final (prevents overriding/inheritance), abstract (incomplete blueprint).\n\n"
            "Worked Examples\n"
            "• Example: Animal a = new Dog(); a.makeSound(); calls Dog's overridden method at runtime.\n"
            "• Use Case: Extensible plugin systems and event handling frameworks.\n\n"
            "Common Mistakes\n"
            "• Forgetting to call super() in a subclass constructor when the parent class lacks a no-argument default constructor."
        ),
    },
    {
        "subject": "Java",
        "topic": "Collections Framework",
        "summary": (
            "Collections Framework — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Unified architecture for grouping and manipulating collections of objects under java.util.\n"
            "• List (Ordered, duplicates allowed): ArrayList (fast O(1) random access), LinkedList (fast O(1) head/tail insertion).\n"
            "• Set (No duplicates): HashSet (O(1) hashing), TreeSet (O(log N) sorted Red-Black tree), LinkedHashSet (maintains insertion order).\n"
            "• Map (Key-Value pairs): HashMap (O(1) bucket array with treeified bins), TreeMap (sorted keys).\n"
            "• Queue / Deque: ArrayDeque, PriorityQueue (Min/Max Heap).\n"
            "• Stream API: Declarative data transformations using map, filter, collect, reduce.\n\n"
            "Worked Examples\n"
            "• Example: Grouping words by length using Java Streams:\n  Map<Integer, List<String>> byLength = words.stream().collect(Collectors.groupingBy(String::length));\n"
            "• Use Case: In-memory caching and indexing user profiles by unique ID for instant lookups.\n\n"
            "Common Mistakes\n"
            "• Modifying a collection inside a standard for-each loop, triggering ConcurrentModificationException. Use Iterator.remove() or collection.removeIf()."
        ),
    },

    # ── Computer Networks ─────────────────────────────────────────────────
    {
        "subject": "Computer Networks",
        "topic": "OSI Model",
        "summary": (
            "OSI Model — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Conceptual 7-Layer architectural framework standardizing network communication functions.\n"
            "• Layer 7 - Application: User-facing network protocols (HTTP, DNS, SMTP, SSH).\n"
            "• Layer 6 - Presentation: Syntax translation, TLS encryption, compression (JSON, JPEG).\n"
            "• Layer 5 - Session: Managing communication sessions and checkpoints (RPC).\n"
            "• Layer 4 - Transport: End-to-end reliable/unreliable transport and flow control (TCP, UDP). Unit: Segment / Datagram.\n"
            "• Layer 3 - Network: Logical IP addressing and best-path routing. Unit: Packet.\n"
            "• Layer 2 - Data Link: Physical MAC addressing, framing, and switch forwarding. Unit: Frame.\n"
            "• Layer 1 - Physical: Raw bit transmission over physical media (Ethernet cables, Fiber, Wi-Fi). Unit: Bits.\n\n"
            "Worked Examples\n"
            "• Example: Data encapsulation journey: Application Payload -> TCP Segment -> IP Packet -> Ethernet Frame -> Physical Electrical/Radio Signals.\n"
            "• Use Case: Structured network troubleshooting (e.g., checking Layer 1 cable lights before checking Layer 3 IP routing).\n\n"
            "Common Mistakes\n"
            "• Confusing Layer 2 Switches (forward frames based on MAC addresses) with Layer 3 Routers (forward packets based on IP addresses)."
        ),
    },
    {
        "subject": "Computer Networks",
        "topic": "TCP & UDP",
        "summary": (
            "TCP & UDP — Full AI Summary\n\n"
            "Core Concepts\n"
            "• TCP (Transmission Control Protocol):\n"
            "  - Connection-oriented, reliable, byte-stream protocol with guaranteed ordered delivery.\n"
            "  - 3-Way Handshake: SYN -> SYN-ACK -> ACK.\n"
            "  - Mechanisms: Sequence numbers, ACKs, Retransmissions, Flow Control (Sliding Window), Congestion Control (Slow Start, Fast Recovery).\n"
            "• UDP (User Datagram Protocol):\n"
            "  - Connectionless, lightweight, unreliable, unordered protocol with minimal 8-byte header overhead.\n"
            "  - No handshakes, no acknowledgements, no retransmissions.\n\n"
            "Worked Examples\n"
            "• TCP Use Cases: Web browsing (HTTP/HTTPS), Secure Shell (SSH), Email (SMTP), File transfer (FTP).\n"
            "• UDP Use Cases: Live video conferencing (Zoom/WebRTC), online multiplayer gaming, DNS lookups, DHCP.\n\n"
            "Common Mistakes\n"
            "• Using TCP for ultra-low latency real-time voice or game telemetry, where retransmission head-of-line blocking creates disruptive lag."
        ),
    },
    {
        "subject": "Computer Networks",
        "topic": "HTTP & HTTPS",
        "summary": (
            "HTTP & HTTPS — Full AI Summary\n\n"
            "Core Concepts\n"
            "• HTTP (Hypertext Transfer Protocol): Stateless application-layer protocol powering world wide web data exchange.\n"
            "• Request Methods: GET (retrieve data), POST (create resource), PUT (replace resource), PATCH (partial update), DELETE (remove resource), OPTIONS (CORS preflight).\n"
            "• HTTP Status Codes: 2xx (Success, 200 OK), 3xx (Redirect, 301/304), 4xx (Client Error, 400 Bad Request, 401 Unauthorized, 404 Not Found), 5xx (Server Error, 500/502).\n"
            "• HTTPS (HTTP Secure): Encrypts communication using TLS/SSL over TCP port 443.\n"
            "• TLS Handshake: Asymmetric encryption (RSA/ECC) establishes a shared symmetric session key (AES) for high-speed encryption with server identity certificates.\n\n"
            "Worked Examples\n"
            "• Example: Browser requesting GET /api/v1/revision/library HTTP/1.1 and receiving application/json response payload with 200 OK.\n"
            "• Use Case: Secure online banking, modern REST/GraphQL APIs, and e-commerce transactions.\n\n"
            "Common Mistakes\n"
            "• Transmitting sensitive auth tokens over plaintext HTTP, making them vulnerable to Man-In-The-Middle (MITM) packet sniffing."
        ),
    },
    {
        "subject": "Computer Networks",
        "topic": "DNS & DHCP",
        "summary": (
            "DNS & DHCP — Full AI Summary\n\n"
            "Core Concepts\n"
            "• DNS (Domain Name System): Distributed database translating human domain names (google.com) to IP addresses (142.250.190.46) over UDP port 53.\n"
            "  - Hierarchy: Root Servers (.) -> TLD Servers (.com) -> Authoritative Servers -> Recursive Resolvers.\n"
            "  - Key Records: A (IPv4), AAAA (IPv6), CNAME (Canonical Alias), MX (Mail), TXT (Verification).\n"
            "• DHCP (Dynamic Host Configuration Protocol): Automatically configures network devices dynamically.\n"
            "  - DORA Process: Discover (client broadcast), Offer (server offer), Request (client request), Acknowledge (server lease confirmation).\n\n"
            "Worked Examples\n"
            "• Example: Connecting a smartphone to Wi-Fi triggers DHCP DORA to assign IP 192.168.1.50 and DNS 8.8.8.8 in under 100ms.\n"
            "• Use Case: Zero-configuration networking in enterprise subnets, home routers, and cloud VPCs.\n\n"
            "Common Mistakes\n"
            "• Setting very high DNS TTLs (Time-To-Live) before server migrations, leading to hours of cached stale IP downtime."
        ),
    },
    {
        "subject": "Computer Networks",
        "topic": "Routing Algorithms",
        "summary": (
            "Routing Algorithms — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Routing algorithms determine the optimal end-to-end path for data packets across interconnected networks.\n"
            "• Intra-Domain (Interior Gateway Protocols - IGP):\n"
            "  - Distance Vector (e.g., RIP): Routers share routing tables with direct neighbors using Bellman-Ford; susceptible to Count-to-Infinity problem.\n"
            "  - Link State (e.g., OSPF, IS-IS): Routers flood link states (LSA) so each router builds full topology and calculates shortest paths via Dijkstra's algorithm.\n"
            "• Inter-Domain (Exterior Gateway Protocols - EGP):\n"
            "  - Path Vector (e.g., BGP - Border Gateway Protocol): Routes traffic between Autonomous Systems (AS) across the global Internet.\n\n"
            "Worked Examples\n"
            "• Example: OSPF dynamically rerouting enterprise packets within 50ms when a primary fiber optic line is severed.\n"
            "• Use Case: Internet service provider (ISP) backbone routing and multi-cloud interconnection.\n\n"
            "Common Mistakes\n"
            "• Confusing Routing (determining optimal global path in the Control Plane) with Forwarding/Switching (moving packet from input port to output port in the Data Plane)."
        ),
    },

    # ── Web Development ──────────────────────────────────────────────────
    {
        "subject": "Web Development",
        "topic": "HTML & CSS Fundamentals",
        "summary": (
            "HTML & CSS Fundamentals — Full AI Summary\n\n"
            "Core Concepts\n"
            "• HTML (HyperText Markup Language) provides the semantic structure of web pages using elements like <div>, <section>, <header>, <article>.\n"
            "• CSS (Cascading Style Sheets) controls visual presentation: layout, colors, typography, spacing, and responsive design.\n"
            "• The Box Model: Every HTML element is a rectangular box comprising content, padding, border, and margin.\n"
            "• Flexbox and CSS Grid are modern layout systems for building responsive, complex page structures.\n"
            "• Semantic HTML improves accessibility, SEO, and code maintainability.\n\n"
            "Worked Examples\n"
            "• Example: Using CSS Grid to create a responsive 3-column layout: display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));\n"
            "• Use Case: Building a responsive portfolio site with Flexbox navigation and Grid-based project gallery.\n\n"
            "Common Mistakes\n"
            "• Using <div> for everything instead of semantic elements (<nav>, <main>, <footer>), hurting accessibility and SEO."
        ),
    },
    {
        "subject": "Web Development",
        "topic": "JavaScript & DOM Manipulation",
        "summary": (
            "JavaScript & DOM Manipulation — Full AI Summary\n\n"
            "Core Concepts\n"
            "• JavaScript is a dynamic, event-driven language that runs in the browser to make web pages interactive.\n"
            "• The DOM (Document Object Model) is a tree-structured representation of HTML that JS can read and modify.\n"
            "• Event handling: addEventListener attaches callbacks to user interactions (click, input, submit, keydown).\n"
            "• ES6+ features: let/const, arrow functions, template literals, destructuring, Promises, async/await.\n"
            "• Fetch API / XMLHttpRequest enables asynchronous communication with backend servers (AJAX).\n\n"
            "Worked Examples\n"
            "• Example: document.getElementById('btn').addEventListener('click', () => { document.querySelector('.output').textContent = 'Clicked!'; });\n"
            "• Use Case: Building a real-time search filter that updates a product list as the user types.\n\n"
            "Common Mistakes\n"
            "• Manipulating the DOM inside loops without batching updates, causing excessive reflows and poor performance."
        ),
    },
    {
        "subject": "Web Development",
        "topic": "REST APIs & HTTP Methods",
        "summary": (
            "REST APIs & HTTP Methods — Full AI Summary\n\n"
            "Core Concepts\n"
            "• REST (Representational State Transfer) is an architectural style for building scalable web services using standard HTTP methods.\n"
            "• GET: Retrieve resources. POST: Create new resources. PUT: Update/replace. PATCH: Partial update. DELETE: Remove.\n"
            "• RESTful APIs are stateless — each request contains all information needed; no server-side session state.\n"
            "• HTTP status codes: 200 OK, 201 Created, 400 Bad Request, 401 Unauthorized, 404 Not Found, 500 Internal Server Error.\n"
            "• JSON is the standard data interchange format for REST APIs.\n\n"
            "Worked Examples\n"
            "• Example: fetch('/api/users', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: 'Alice'}) });\n"
            "• Use Case: Building a CRUD backend for a task management app with Express.js or Flask.\n\n"
            "Common Mistakes\n"
            "• Using GET requests for operations that modify server state (e.g., deleting a record via GET /delete/5)."
        ),
    },

    # ── Software Engineering ─────────────────────────────────────────────
    {
        "subject": "Software Engineering",
        "topic": "SDLC Models",
        "summary": (
            "SDLC Models — Full AI Summary\n\n"
            "Core Concepts\n"
            "• SDLC (Software Development Life Cycle) defines phases: Requirements → Design → Implementation → Testing → Deployment → Maintenance.\n"
            "• Waterfall Model: Linear sequential approach; each phase must complete before the next begins. Best for well-defined, stable requirements.\n"
            "• Agile Model: Iterative and incremental; delivers working software in short sprints (2-4 weeks). Embraces changing requirements.\n"
            "• Spiral Model: Combines iterative development with risk analysis at each loop. Suitable for large, high-risk projects.\n"
            "• V-Model: Extension of Waterfall where each development phase has a corresponding testing phase.\n\n"
            "Worked Examples\n"
            "• Example: A 2-week Agile sprint delivering user login + registration features with daily standups and sprint review.\n"
            "• Use Case: Government defense projects using Waterfall due to strict, unchanging regulatory requirements.\n\n"
            "Common Mistakes\n"
            "• Choosing Waterfall for projects with evolving requirements, leading to costly late-stage changes."
        ),
    },
    {
        "subject": "Software Engineering",
        "topic": "Design Patterns",
        "summary": (
            "Design Patterns — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Design Patterns are proven, reusable solutions to common software design problems (Gang of Four - GoF).\n"
            "• Creational Patterns: Singleton (one instance), Factory Method (delegate object creation), Builder (step-by-step construction).\n"
            "• Structural Patterns: Adapter (interface compatibility), Decorator (dynamic behavior addition), Facade (simplified interface).\n"
            "• Behavioral Patterns: Observer (event subscription), Strategy (interchangeable algorithms), Command (encapsulate requests as objects).\n"
            "• MVC (Model-View-Controller): Separates data, presentation, and control logic for maintainable web applications.\n\n"
            "Worked Examples\n"
            "• Example: Singleton pattern for a database connection pool: private constructor, static getInstance() returns the single shared instance.\n"
            "• Use Case: Observer pattern in a real-time notification system where multiple UI components subscribe to data changes.\n\n"
            "Common Mistakes\n"
            "• Over-engineering with patterns — applying complex patterns where simple procedural code would suffice."
        ),
    },
    {
        "subject": "Software Engineering",
        "topic": "Software Testing & QA",
        "summary": (
            "Software Testing & QA — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Unit Testing: Tests individual functions/methods in isolation (e.g., JUnit, pytest). The foundation of test pyramids.\n"
            "• Integration Testing: Verifies interactions between modules/components work correctly together.\n"
            "• System Testing: End-to-end testing of the complete application against requirements.\n"
            "• Black-box vs White-box: Black-box tests functionality without knowing internal code; White-box tests internal logic paths.\n"
            "• Test-Driven Development (TDD): Write failing tests first → implement code to pass → refactor. Red-Green-Refactor cycle.\n\n"
            "Worked Examples\n"
            "• Example: @Test void testAdd() { assertEquals(5, Calculator.add(2, 3)); } — JUnit unit test for an add method.\n"
            "• Use Case: CI/CD pipeline running automated regression tests on every pull request before merge.\n\n"
            "Common Mistakes\n"
            "• Writing tests that depend on execution order or external state, making them flaky and unreliable."
        ),
    },

    # ── Artificial Intelligence ──────────────────────────────────────────
    {
        "subject": "Artificial Intelligence",
        "topic": "Search Algorithms in AI",
        "summary": (
            "Search Algorithms in AI — Full AI Summary\n\n"
            "Core Concepts\n"
            "• AI Search explores a state space to find a solution path from an initial state to a goal state.\n"
            "• Uninformed (Blind) Search: BFS (complete, optimal for uniform cost), DFS (memory-efficient, not optimal), Iterative Deepening DFS.\n"
            "• Informed (Heuristic) Search: A* uses f(n) = g(n) + h(n) where g = path cost, h = heuristic estimate to goal.\n"
            "• Admissible Heuristic: Never overestimates the true cost — guarantees A* finds the optimal solution.\n"
            "• Adversarial Search: Minimax algorithm with Alpha-Beta pruning for two-player zero-sum games (e.g., Chess, Tic-Tac-Toe).\n\n"
            "Worked Examples\n"
            "• Example: A* solving an 8-puzzle using Manhattan distance heuristic — expands fewer nodes than BFS.\n"
            "• Use Case: GPS navigation systems using A* to find shortest driving routes in real-time.\n\n"
            "Common Mistakes\n"
            "• Using an inadmissible heuristic with A*, which can cause the algorithm to miss the optimal solution."
        ),
    },
    {
        "subject": "Artificial Intelligence",
        "topic": "Machine Learning Basics",
        "summary": (
            "Machine Learning Basics — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Machine Learning enables systems to learn patterns from data without being explicitly programmed.\n"
            "• Supervised Learning: Labeled training data → model learns mapping (Classification: discrete output, Regression: continuous output).\n"
            "• Unsupervised Learning: No labels → model discovers hidden structure (Clustering: K-Means, Hierarchical; Dimensionality Reduction: PCA).\n"
            "• Key algorithms: Linear Regression, Logistic Regression, Decision Trees, Random Forest, SVM, K-Nearest Neighbors.\n"
            "• Overfitting vs Underfitting: Overfitting memorizes training data (high variance); Underfitting misses patterns (high bias).\n\n"
            "Worked Examples\n"
            "• Example: from sklearn.linear_model import LinearRegression; model = LinearRegression(); model.fit(X_train, y_train); predictions = model.predict(X_test)\n"
            "• Use Case: Email spam classification using Naive Bayes trained on labeled spam/ham datasets.\n\n"
            "Common Mistakes\n"
            "• Training and testing on the same dataset — always use train/test split or cross-validation to evaluate generalization."
        ),
    },
    {
        "subject": "Artificial Intelligence",
        "topic": "Neural Networks & Deep Learning",
        "summary": (
            "Neural Networks & Deep Learning — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Artificial Neural Networks (ANN) are composed of interconnected layers of neurons (nodes) that learn representations.\n"
            "• Architecture: Input Layer → Hidden Layers → Output Layer. Each connection has a learnable weight.\n"
            "• Activation Functions: ReLU (most common for hidden layers), Sigmoid (binary output), Softmax (multi-class output).\n"
            "• Backpropagation: Computes gradients of the loss function with respect to weights using the chain rule, then updates weights via gradient descent.\n"
            "• CNNs (Convolutional Neural Networks) for images, RNNs/LSTMs for sequences, Transformers for NLP.\n\n"
            "Worked Examples\n"
            "• Example: model = Sequential([Dense(128, activation='relu'), Dense(10, activation='softmax')]); model.compile(optimizer='adam', loss='categorical_crossentropy')\n"
            "• Use Case: Image classification on CIFAR-10 using a CNN with Conv2D, MaxPooling, and Dense layers.\n\n"
            "Common Mistakes\n"
            "• Not normalizing input data (e.g., pixel values 0-255 instead of 0-1), causing slow convergence or training failure."
        ),
    },

    # ── Computer Organization ────────────────────────────────────────────
    {
        "subject": "Computer Organization",
        "topic": "Number Systems & Data Representation",
        "summary": (
            "Number Systems & Data Representation — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Binary (base-2), Octal (base-8), Decimal (base-10), Hexadecimal (base-16) are the fundamental number systems.\n"
            "• Signed integer representation: Sign-Magnitude, 1's Complement, 2's Complement (most widely used in modern hardware).\n"
            "• 2's Complement: Negate by flipping all bits and adding 1. Range for n bits: -2^(n-1) to 2^(n-1)-1.\n"
            "• IEEE 754 Floating Point: Sign (1 bit) + Exponent (8/11 bits) + Mantissa (23/52 bits) for single/double precision.\n"
            "• Character encoding: ASCII (7-bit, 128 chars), Unicode/UTF-8 (variable-length, supports all world scripts).\n\n"
            "Worked Examples\n"
            "• Example: Converting -13 to 8-bit 2's complement: 13 = 00001101 → flip: 11110010 → add 1: 11110011.\n"
            "• Use Case: Understanding why floating-point 0.1 + 0.2 ≠ 0.3 in most programming languages.\n\n"
            "Common Mistakes\n"
            "• Forgetting that 2's complement has one more negative number than positive (e.g., -128 to +127 for 8 bits)."
        ),
    },
    {
        "subject": "Computer Organization",
        "topic": "CPU Architecture & Instruction Cycle",
        "summary": (
            "CPU Architecture & Instruction Cycle — Full AI Summary\n\n"
            "Core Concepts\n"
            "• CPU components: ALU (arithmetic/logic), Control Unit (instruction decoding/sequencing), Registers (fast local storage), Program Counter.\n"
            "• Instruction Cycle: Fetch (read instruction from memory) → Decode (interpret opcode) → Execute (perform operation) → Store (write result).\n"
            "• RISC (Reduced Instruction Set) vs CISC (Complex Instruction Set): RISC uses simple, fixed-length instructions; CISC uses variable-length, multi-step instructions.\n"
            "• Pipelining: Overlapping instruction stages to increase throughput. A 5-stage pipeline (IF, ID, EX, MEM, WB) can ideally process one instruction per clock cycle.\n"
            "• Hazards: Data hazards (RAW dependency), Control hazards (branch misprediction), Structural hazards (resource conflicts).\n\n"
            "Worked Examples\n"
            "• Example: 5-stage pipeline executing ADD R1,R2,R3 | SUB R4,R1,R5 — data hazard on R1 resolved by forwarding/bypassing.\n"
            "• Use Case: ARM (RISC) processors in smartphones vs x86 (CISC) in desktops — trade-offs in power vs performance.\n\n"
            "Common Mistakes\n"
            "• Assuming pipelining always gives N× speedup — pipeline stalls and hazards reduce real-world improvement."
        ),
    },
    {
        "subject": "Computer Organization",
        "topic": "Memory Hierarchy & Cache",
        "summary": (
            "Memory Hierarchy & Cache — Full AI Summary\n\n"
            "Core Concepts\n"
            "• Memory Hierarchy (fastest to slowest): Registers → L1 Cache → L2 Cache → L3 Cache → RAM (DRAM) → SSD/HDD.\n"
            "• Cache exploits Temporal Locality (recently accessed data reused) and Spatial Locality (nearby data accessed together).\n"
            "• Cache mapping: Direct-mapped (one possible location), Fully Associative (any location), Set-Associative (hybrid, N-way).\n"
            "• Cache miss types: Compulsory (first access), Capacity (cache too small), Conflict (mapping collision in direct-mapped/set-associative).\n"
            "• Write policies: Write-Through (write to cache + memory simultaneously) vs Write-Back (write to cache, flush to memory later).\n\n"
            "Worked Examples\n"
            "• Example: 4-way set-associative cache with 256 sets, 64-byte blocks: Set index = (Address / 64) mod 256.\n"
            "• Use Case: Optimizing matrix multiplication by blocking (tiling) to maximize L1 cache hits.\n\n"
            "Common Mistakes\n"
            "• Confusing cache size with block size — cache size = number of sets × associativity × block size."
        ),
    },
]

