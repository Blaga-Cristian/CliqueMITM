#include <bits/stdc++.h>

using namespace std;

using u128 = unsigned __int128;
using u64 = uint64_t;
using u32 = uint32_t;

string toDecimal(u128 value) {
    if (value == 0) return "0";

    string result;
    while (value > 0) {
        result.push_back('0' + value % 10);
        value /= 10;
    }
    reverse(result.begin(), result.end());
    return result;
}

int firstBit(u128 mask) {
    u64 low = static_cast<u64>(mask);
    return low ? __builtin_ctzll(low)
               : 64 + __builtin_ctzll(static_cast<u64>(mask >> 64));
}

int popcount(u128 mask) {
    return __builtin_popcountll(static_cast<u64>(mask)) +
           __builtin_popcountll(static_cast<u64>(mask >> 64));
}

struct Graph {
    int n;
    vector<u128> adj;
    long long m = 0;

    explicit Graph(int size = 0) : n(size), adj(size, 0) {
        if (n < 0 || n > 120) {
            throw runtime_error("Maximum 120 vertices (128-bit clique counter)");
        }
    }

    void addEdge(int u, int v) {
        if (u < 0 || v < 0 || u >= n || v >= n) {
            throw runtime_error("edge index out of range");
        }
        if (u == v) return;

        u128 bit = static_cast<u128>(1) << v;
        if ((adj[u] & bit) == 0) {
            adj[u] |= bit;
            adj[v] |= static_cast<u128>(1) << u;
            ++m;
        }
    }

    u128 allVertices() const {
        return n ? (static_cast<u128>(1) << n) - 1 : 0;
    }
};

Graph readGraph(const string& path) {
    ifstream input(path);
    if (!input) throw runtime_error("Can't open " + path);

    string line;
    int n = -1, m = -1;

    while (getline(input, line)) {
        if (line.empty() || line[0] == '#' || line[0] == 'c') continue;

        istringstream stream(line);
        if (line[0] == 'p') {
            string marker, format;
            stream >> marker >> format >> n >> m;
        } else {
            stream >> n >> m;
        }
        break;
    }

    if (n < 0 || m < 0) throw runtime_error("Bad graph header");

    Graph graph(n);
    for (int i = 0; i < m; ++i) {
        int u, v;
        if (!(input >> u >> v)) throw runtime_error("Bad edge list");
        graph.addEdge(u, v);
    }
    return graph;
}

struct Timeout {};

// Exact global clique histogram. SCT recurrence is implemented independently
// from the paper; no original Pivoter code is included here.
struct Solver {
    const Graph& graph;
    int budget;
    string order, mode;
    double cutoffSeconds;
    u64 nodeLimit;
    u128 remaining;
    vector<u128> counts;
    vector<vector<u128>> choose, buckets;
    vector<u32> crossNeighbors, internalNeighbors, offsets, dp;
    vector<u128> common, any;
    u32 fullMask = 0;
    int supportSize = 0;
    u64 nodes = 0, leaves = 0, blocks = 0, preprocessEntries = 0;
    u64 directStates = 0, transformVisits = 0, directLeaves = 0, transformLeaves = 0, shortcutLeaves = 0;
    bool timedOut = false;
    double selectionMs = 0, dpMs = 0, dfsMs = 0;
    chrono::steady_clock::time_point startedAt;

    Solver(const Graph& g, int b, string o, string m, double sec, u64 limit)
        : graph(g), budget(b), order(move(o)), mode(move(m)), cutoffSeconds(sec),
          nodeLimit(limit), remaining(g.allVertices()), counts(g.n + 1),
          choose(g.n + 1, vector<u128>(g.n + 1)),
          buckets(g.n + 1, vector<u128>(g.n + 1)) {
        if (budget < 1 || budget > 25) throw runtime_error("budget must be 1..25");
        for (int i = 0; i <= graph.n; ++i) {
            choose[i][0] = choose[i][i] = 1;
            for (int j = 1; j < i; ++j) choose[i][j] = choose[i-1][j-1] + choose[i-1][j];
        }
    }

    double elapsedMs() const {
        return chrono::duration<double, milli>(chrono::steady_clock::now() - startedAt).count();
    }

    void checkLimits() const {
        if (nodeLimit && nodes + directStates + transformVisits > nodeLimit) throw Timeout{};
        if (cutoffSeconds > 0 && elapsedMs() > cutoffSeconds * 1000) throw Timeout{};
    }

    // Count cliques of sizes 0, 1, 2, and 3 in an induced vertex subset.
    u64 countUpToThree(u128 vertices) const {
        u64 count = 1;
        u128 a = vertices;

        while (a) {
            int v = firstBit(a);
            a &= a - 1;
            ++count;

            u128 b = a & graph.adj[v];
            while (b) {
                int w = firstBit(b);
                b &= b - 1;
                ++count;
                count += popcount(b & graph.adj[w]);
            }
        }
        return count;
    }

    vector<int> chooseSupport() const {
        vector<int> vertices;
        u128 candidates = remaining;
        while (candidates) {
            int v = firstBit(candidates);
            candidates &= candidates - 1;
            vertices.push_back(v);
        }

        if (order == "peel" || order == "clique3") {
            int leftTarget = max(0, static_cast<int>(vertices.size()) - budget);
            u128 left = 0;
            u128 pool = remaining;

            while (popcount(left) < leftTarget) {
                u64 bestScore = ULLONG_MAX;
                int best = -1;
                int bestDegree = INT_MAX;
                u128 choices = pool;

                while (choices) {
                    int v = firstBit(choices);
                    choices &= choices - 1;

                    int degree = popcount(graph.adj[v] & remaining);
                    u64 score = order == "peel"
                        ? popcount(graph.adj[v] & pool)
                        : countUpToThree(graph.adj[v] & left);

                    if (score < bestScore ||
                        (score == bestScore && degree < bestDegree) ||
                        (score == bestScore && degree == bestDegree && (best == -1 || v < best))) {
                        bestScore = score;
                        bestDegree = degree;
                        best = v;
                    }
                }

                left |= static_cast<u128>(1) << best;
                pool &= ~(static_cast<u128>(1) << best);
            }

            vector<int> support;
            while (pool) {
                int v = firstBit(pool);
                pool &= pool - 1;
                support.push_back(v);
            }
            return support;
        }

        vector<pair<int, int>> ranked;
        for (int v : vertices) {
            ranked.push_back({popcount(remaining & graph.adj[v]), v});
        }
        stable_sort(ranked.begin(), ranked.end(), [&](auto a, auto b) {
            if (a.first != b.first) {
                return order == "low" ? a.first < b.first : a.first > b.first;
            }
            return a.second < b.second;
        });

        vector<int> support;
        for (int i = 0; i < min(budget, static_cast<int>(ranked.size())); ++i) {
            support.push_back(ranked[i].second);
        }
        return support;
    }

    // Same compact support polynomial DP as the pre-existing block solver.
    // In addition, cache the exterior common/union neighborhood of every mask.
    void buildDP(const vector<int>& support, u128 exterior) {
        supportSize = support.size();
        fullMask = (1U << supportSize) - 1;
        internalNeighbors.assign(supportSize, 0);
        crossNeighbors.assign(graph.n, 0);
        vector<u128> out(supportSize);
        for (int j = 0; j < supportSize; ++j) {
            out[j] = graph.adj[support[j]] & exterior;
            for (int v = 0; v < graph.n; ++v)
                if (graph.adj[v] & (u128(1) << support[j]))
                    crossNeighbors[v] |= 1U << j;
        }
        for (int j = 0; j < supportSize; ++j)
            internalNeighbors[j] = crossNeighbors[support[j]];

        const size_t size = size_t(1) << supportSize;
        offsets.resize(size + 1);
        offsets[0] = 0;
        for (size_t m = 0; m < size; ++m)
            offsets[m+1] = offsets[m] + 1 + __builtin_popcountll(m);
        dp.resize(offsets.back());
        common.resize(size);
        any.resize(size);
        common[0] = exterior;
        any[0] = 0;
        dp[0] = 1;
        for (u32 m = 1; m < size; ++m) {
            if (!(m & 65535)) checkLimits();
            int v = __builtin_ctz(m);
            u32 rest = m & (m-1);
            u32 withMask = rest & internalNeighbors[v];
            common[m] = common[rest] & out[v];
            any[m] = any[rest] | out[v];
            u32* dst = dp.data() + offsets[m];
            const u32* without = dp.data() + offsets[rest];
            const u32* with = dp.data() + offsets[withMask];
            int len = __builtin_popcount(m);
            int withLen = __builtin_popcount(withMask);
            dst[0] = 1;
            for (int i = 1; i <= len; ++i)
                dst[i] = (i < len ? without[i] : 0) +
                         (i-1 <= withLen ? with[i-1] : 0);
        }
        preprocessEntries += size;
    }

    // Add nonempty support cliques, and p fully compatible optional vertices.
    void addRow(u32 a, int h, int p) {
        const u32* row = dp.data() + offsets[a];
        for (int i = 1, end = __builtin_popcount(a); i <= end; ++i)
            buckets[h+i][p] += row[i];
    }

    // Direct (primal) computation. A vertex adjacent to all remaining support
    // vertices contributes a free binomial factor; a vertex adjacent to none
    // cannot occur in a clique touching the support. Other vertices split.
    void direct(u32 a, u128 p, int h, int free) {
        ++directStates;
        if (!(directStates & 4095)) checkLimits();
        p &= any[a];
        u128 universal = p & common[a];
        free += popcount(universal);
        p ^= universal;
        if (!p) {
            addRow(a, h, free);
            return;
        }
        int v = firstBit(p);
        p &= p-1;
        direct(a, p, h, free);                      // exclude v
        direct(a & crossNeighbors[v], p, h+1, free); // include v (nonempty)
    }

    // Dual (transformed) computation: enumerate only nonempty support cliques.
    // Each contributes a monomial times a binomial, accumulated by exponents.
    void transformed(u32 candidates, u32 selected, u128 p, int h, int free, int sz) {
        while (candidates) {
            int v = __builtin_ctz(candidates);
            u32 b = 1U << v;
            candidates ^= b;
            u32 t = selected | b;
            ++transformVisits;
            if (!(transformVisits & 4095)) checkLimits();
            int compatible = popcount(common[t] & p);
            ++buckets[h+sz+1][free+compatible];
            transformed(candidates & internalNeighbors[v], t, p, h, free, sz+1);
        }
    }

    void processLeaf(u32 a, int h, u128 p) {
        ++leaves;
        p &= any[a];
        u128 universal = p & common[a];
        int free = popcount(universal);
        p ^= universal;
        if (!p) {
            ++shortcutLeaves;
            addRow(a, h, free);
            return;
        }
        bool useDirect = mode == "direct";
        if (mode == "adaptive") {
            // Compare simple upper bounds (primal subsets vs actual support
            // clique count); not a guarantee of which kernel is faster.
            int q = popcount(p);
            if (q > supportSize) useDirect = false;
            else if (q <= 2) useDirect = true;
            else {
                const u32* row = dp.data() + offsets[a];
                u32 total = 0;
                for (int i = 1, end = __builtin_popcount(a); i <= end; ++i) total += row[i];
                useDirect = (1ULL << q) <= total;
            }
        }
        if (useDirect) {
            ++directLeaves;
            direct(a, p, h, free);
        } else {
            ++transformLeaves;
            transformed(a, 0, p, h, free, 0);
        }
    }

    int choosePivot(u128 candidates) const {
        int p = -1, best = -1;
        int maximum = popcount(candidates)-1;
        auto scan = candidates;
        while (scan) {
            int v = firstBit(scan);
            scan &= scan-1;
            int degree = popcount(candidates & graph.adj[v]);
            if (degree > best) {
                best = degree;
                p = v;
                if (degree == maximum) break;
            }
        }
        return p;
    }

    // Pivoter on the exterior. Mandatory compatibility is carried down the
    // tree; optional compatibility is handled separately at each leaf.
    void sct(u128 candidates, u32 a, int h, u128 p) {
        if (!a) return;
        ++nodes;
        if (!(nodes & 4095)) checkLimits();
        // Vertices adjacent to none of the remaining support cannot occur.
        candidates &= any[a];
        if (!candidates) {
            processLeaf(a, h, p);
            return;
        }
        int v = choosePivot(candidates);
        u128 neighbors = graph.adj[v];
        sct(candidates & neighbors, a, h, p | (u128(1) << v));
        u128 nonneighbors = candidates & ~(neighbors | (u128(1) << v));
        while (nonneighbors) {
            int w = firstBit(nonneighbors);
            u128 b = u128(1) << w;
            nonneighbors ^= b;
            candidates ^= b; // exclude previously processed hold vertices
            sct(candidates & graph.adj[w], a & crossNeighbors[w], h+1, p);
        }
    }

    // Same bitset pivot engine without support preprocessing: matched baseline.
    void pure(u128 candidates, int h, int p) {
        ++nodes;
        if (!(nodes & 4095)) checkLimits();
        if (!candidates) {
            ++leaves;
            ++buckets[h][p];
            return;
        }
        int v = choosePivot(candidates);
        u128 neighbors = graph.adj[v];
        pure(candidates & neighbors, h, p+1);
        u128 nonneighbors = candidates & ~(neighbors | (u128(1) << v));
        while (nonneighbors) {
            int w = firstBit(nonneighbors);
            u128 b = u128(1) << w;
            nonneighbors ^= b;
            candidates ^= b;
            pure(candidates & graph.adj[w], h+1, p);
        }
    }

    // Standard degeneracy orientation + one mandatory root vertex per call.
    void pureWithDegeneracy(u128 candidates) {
        vector<int> ordering;
        for (u128 rem = candidates; rem;) {
            int v = -1, best = INT_MAX;
            for (u128 scan = rem; scan; scan &= scan-1) {
                int w = firstBit(scan);
                int degree = popcount(rem & graph.adj[w]);
                if (degree < best) { best = degree; v = w; }
            }
            ordering.push_back(v);
            rem ^= u128(1) << v;
        }
        for (int v : ordering) {
            candidates ^= u128(1) << v;
            pure(candidates & graph.adj[v], 1, 0);
        }
    }

    void finishBuckets() {
        for (int i = 0; i <= graph.n; ++i)
            for (int p = 0; p+i <= graph.n; ++p)
                if (buckets[i][p])
                    for (int j = 0; j <= p; ++j)
                        counts[i+j] += buckets[i][p] * choose[p][j];
    }

    void run() {
        startedAt = chrono::steady_clock::now();
        counts[0] = 1;
        try {
            if (mode == "pure" || mode == "pure-root") {
                if (mode == "pure") pureWithDegeneracy(remaining);
                else { pure(remaining, 0, 0); counts[0] = 0; }
                dfsMs = elapsedMs();
            } else {
                while (remaining) {
                    checkLimits();
                    ++blocks;
                    // If the residual fits entirely in the support budget,
                    // there are no cross queries; avoid a pointless DP table.
                    if (popcount(remaining) <= budget) {
                        auto t = elapsedMs();
                        pureWithDegeneracy(remaining);
                        dfsMs += elapsedMs() - t;
                        break;
                    }
                    auto t = elapsedMs();
                    auto support = chooseSupport();
                    selectionMs += elapsedMs() - t;
                    u128 supportMask = 0;
                    for (int v : support) supportMask |= u128(1) << v;
                    u128 exterior = remaining & ~supportMask;
                    t = elapsedMs();
                    buildDP(support, exterior);
                    dpMs += elapsedMs() - t;
                    t = elapsedMs();
                    sct(exterior, fullMask, 0, 0); // includes empty exterior clique
                    dfsMs += elapsedMs() - t;
                    remaining = exterior;
                }
            }
            finishBuckets();
            checkLimits();
        } catch (const Timeout&) {
            timedOut = true;
        }
    }
};

int main(int argc, char** argv) {
    try {
        if (argc < 2) {
            cerr << "Usage: pivot_mitm graph.edges --mode adaptive|direct|transform|pure|pure-root "
                    "--budget 16 --order high|low|peel|clique3 --seconds 10 --node-limit 0\n";
            return 1;
        }
        string mode = "adaptive", order = "clique3";
        int budget = 16;
        double seconds = 10;
        u64 nodeLimit = 0;
        for (int i = 2; i < argc; ++i) {
            string key = argv[i];
            if (i+1 == argc) throw runtime_error("missing option value");
            string value = argv[++i];
            if (key == "--mode") mode = value;
            else if (key == "--budget") budget = stoi(value);
            else if (key == "--order") order = value;
            else if (key == "--seconds") seconds = stod(value);
            else if (key == "--node-limit") nodeLimit = stoull(value);
            else throw runtime_error("unknown option: " + key);
        }
        if (mode != "direct" && mode != "transform" && mode != "adaptive" &&
            mode != "pure" && mode != "pure-root") throw runtime_error("unknown mode");
        if (order != "high" && order != "low" && order != "peel" && order != "clique3")
            throw runtime_error("unknown order");
        auto graph = readGraph(argv[1]);
        Solver solver(graph, budget, order, mode, seconds, nodeLimit);
        solver.run();
        cout << fixed << setprecision(4)
             << "status=" << (solver.timedOut ? "LIMIT" : "COMPLETE")
             << " n=" << graph.n << " m=" << graph.m << " mode=" << mode
             << " budget=" << budget << " order=" << order
             << " ms=" << solver.elapsedMs()
             << " nodes=" << solver.nodes << " leaves=" << solver.leaves
             << " blocks=" << solver.blocks << " dp_states=" << solver.preprocessEntries
             << " direct_states=" << solver.directStates << " transform_visits=" << solver.transformVisits
             << " direct_leaves=" << solver.directLeaves << " transform_leaves=" << solver.transformLeaves
             << " shortcut_leaves=" << solver.shortcutLeaves
             << " selection_ms=" << solver.selectionMs << " dp_ms=" << solver.dpMs
             << " dfs_ms=" << solver.dfsMs;
        if (!solver.timedOut) {
            cout << " counts=";
            for (int i = 0; i <= graph.n; ++i) {
                if (i) cout << ',';
                cout << toDecimal(solver.counts[i]);
            }
        }
        cout << '\n';
        return solver.timedOut ? 3 : 0;
    } catch (const exception& error) {
        cerr << error.what() << '\n';
        return 2;
    }
}
