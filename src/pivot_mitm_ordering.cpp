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
    vector<int> originalId;
    long long m = 0;

    explicit Graph(int size = 0) : n(size), adj(size, 0), originalId(size) {
        iota(originalId.begin(),originalId.end(),0);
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

// Deterministic greedy DSATUR coloring of an induced residual graph.
// Maximize saturation, then initial residual degree, then original vertex ID.
vector<vector<int>> colorClasses(const Graph& g, u128 rem) {
    vector<bitset<256>> forbidden(g.n);
    vector<int> degree(g.n);
    vector<vector<int>> classes;
    for(auto scan=rem;scan;) {
        int v=firstBit(scan); scan &= scan-1;
        degree[v]=popcount(rem & g.adj[v]);
    }
    while(rem) {
        int v=-1, sat=-1;
        auto scan=rem;
        while(scan) {
            int w=firstBit(scan); scan &= scan-1;
            int d=(int)forbidden[w].count();
            if(d>sat || (d==sat && (degree[w]>degree[v] ||
                (degree[w]==degree[v] && g.originalId[w]<g.originalId[v])))) {
                v=w;sat=d;
            }
        }
        int color=0;
        while(forbidden[v].test(color)) ++color;
        if(color==(int)classes.size()) classes.emplace_back();
        classes[color].push_back(v);
        rem ^= u128(1) << v;
        scan=rem & g.adj[v];
        while(scan) {
            int w=firstBit(scan); scan &= scan-1;
            forbidden[w].set(color);
        }
    }
    // Largest independent classes first, with stable DSATUR class-order ties.
    stable_sort(classes.begin(),classes.end(),[](auto& a,auto& b){return a.size()>b.size();});
    for(auto& c:classes) sort(c.begin(),c.end(),[&](int a,int b){return g.originalId[a]<g.originalId[b];});
    return classes;
}

// Pack the support budget using whole color classes as far as possible
// (small 0/1 subset sum); split at most one remaining class.
vector<int> colorSupport(const Graph& g, u128 rem, int budget) {
    auto cls=colorClasses(g,rem);
    int target=min(budget,popcount(rem));
    vector<vector<int>> members(target+1);
    vector<bool> ok(target+1);
    ok[0]=true;
    for(int i=0;i<(int)cls.size();++i) {
        int w=cls[i].size();
        for(int p=target-w;p>=0;--p) if(ok[p] && !ok[p+w]) {
            ok[p+w]=true;members[p+w]=members[p];members[p+w].push_back(i);
        }
    }
    int filled=target;
    while(!ok[filled]) --filled;
    vector<int> support;
    vector<bool> chosen(cls.size());
    for(int i:members[filled]) {
        chosen[i]=true;
        support.insert(support.end(),cls[i].begin(),cls[i].end());
    }
    if(filled<target) {
        int take=target-filled,best=-1;
        for(int i=0;i<(int)cls.size();++i)
            if(!chosen[i] && (int)cls[i].size()>=take &&
               (best<0 || cls[i].size()<cls[best].size())) best=i;
        assert(best>=0);
        support.insert(support.end(),cls[best].begin(),cls[best].begin()+take);
    }
    sort(support.begin(),support.end(),[&](int a,int b){return g.originalId[a]<g.originalId[b];});
    return support;
}

// Relabel the complete graph by a deterministic min-residual-degree peeling
// order. Original IDs remain available for support selection/tie breaking.
// Relabeling changes SCT pivot ties, hold order, and direct optional order,
// but does not change the support blocks selected by a fixed policy.
Graph relabelGraph(Graph g, const string& layout) {
    if (layout == "input") return g;
    vector<int> perm;
    if(layout=="coloring") {
        for(auto& c:colorClasses(g,g.allVertices())) perm.insert(perm.end(),c.begin(),c.end());
    } else for (u128 rem=g.allVertices(); rem;) {
        int v=-1, best=INT_MAX;
        auto scan=rem;
        while (scan) {
            int w=firstBit(scan);
            scan &= scan-1;
            int d=popcount(g.adj[w] & rem);
            if (d<best) {best=d;v=w;}
        }
        perm.push_back(v);
        rem ^= u128(1) << v;
    }
    if (layout == "reverse-degeneracy") reverse(perm.begin(),perm.end());
    Graph reordered(g.n);
    for(int i=0;i<g.n;++i) {
        reordered.originalId[i]=g.originalId[perm[i]];
        for(int j=0;j<i;++j)
            if (g.adj[perm[i]] & (u128(1) << perm[j])) reordered.addEdge(i,j);
    }
    return reordered;
}

struct Timeout {};

// Exact global clique histogram. SCT recurrence is implemented independently
// from the paper; no original Pivoter code is included here.
struct Solver {
    const Graph& graph;
    int budget;
    string order, mode;
    int pivotPolicy; // 0 degree, 1 support-tie, 2 optional-cost, 3 hold-cost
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
    u64 supportSignature = 14695981039346656037ULL;
    bool timedOut = false;
    double selectionMs = 0, dpMs = 0, dfsMs = 0;
    chrono::steady_clock::time_point startedAt;

    Solver(const Graph& g, int b, string o, string m, double sec, u64 limit, int pivot)
        : graph(g), budget(b), order(move(o)), mode(move(m)), pivotPolicy(pivot), cutoffSeconds(sec),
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
        if(order=="coloring") return colorSupport(graph,remaining,budget);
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
                        (score == bestScore && degree == bestDegree && (best == -1 || graph.originalId[v] < graph.originalId[best]))) {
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
            sort(support.begin(),support.end(),[&](int a,int b){return graph.originalId[a]<graph.originalId[b];});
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
            return graph.originalId[a.second] < graph.originalId[b.second];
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

    // Support-aware alternatives change only the legal pivot choice in the SCT.
    // C has already been filtered to vertices compatible with at least one A.
    // With U=common[A] (universally compatible vertices), an optional v in U
    // remains free even when A shrinks. A hold w outside U shrinks A.
    int chooseSupportPivot(u128 c, u32 a, u128 path) const {
        if (pivotPolicy == 0) return choosePivot(c);
#ifdef ENABLE_FILTERED_LOOKAHEAD
        // Decision-preserving fast path: singleton A means every surviving C
        // vertex is universal. All support-aware primary/tie scores then
        // reduce to plain max-degree. Avoid their hot-path scoring overhead.
        if ((a & (a-1))==0) return choosePivot(c);
#endif
        int n=popcount(c);
#ifdef ENABLE_FILTERED_LOOKAHEAD
        if(n==1) return firstBit(c);
#endif
        int best=-1, bestCost=INT_MAX, bestDegree=-1, bestUniversal=-1, bestCoverage=-1;
        const u128 universal = common[a] & c;
#ifdef ENABLE_FILTERED_LOOKAHEAD
        if(universal==c) return choosePivot(c);
        // Estimate the actual size of each hold child's filtered candidate set,
        // before removing earlier hold siblings. Group by relative size bins.
        u128 large1=0,large2=0,large3=0;
        if(pivotPolicy==4) {
            if(n<8 || __builtin_popcount(a)<=1 || popcount(universal)==n) return choosePivot(c);
            auto look=c;
            while(look) {
                int w=firstBit(look); look &= look-1;
                int z=popcount(c & graph.adj[w] & any[a & crossNeighbors[w]]);
                if(4*z>=n) large1 |= u128(1) << w;
                if(2*z>=n) large2 |= u128(1) << w;
                if(4*z>=3*n) large3 |= u128(1) << w;
            }
        }
#endif
        // An extra partial pivot can double primal subset work, but once
        // q >= |A| the dual bound is already no larger than 2^q.
        bool penalize = true;
        if(pivotPolicy == 2) {
            int q=popcount(path & any[a] & ~common[a]);
            penalize = q < __builtin_popcount(a);
        }
        auto scan=c;
        while(scan) {
            int v=firstBit(scan);
            scan &= scan-1;
            u128 neighbors = c & graph.adj[v];
            int deg = popcount(neighbors);
            int hold = n-1-deg;
            int isUniversal = (crossNeighbors[v]&a)==a;
            int cost;
            if (pivotPolicy == 1) cost=hold;
            else if (pivotPolicy == 2) cost=(hold+1)*(penalize && !isUniversal ? 2 : 1);
#ifdef ENABLE_FILTERED_LOOKAHEAD
            else if(pivotPolicy==4) {
                u128 holds=c & ~(neighbors | (u128(1) << v));
                cost=2*(hold+popcount(holds&large1)+2*popcount(holds&large2)+4*popcount(holds&large3))+!isUniversal;
            }
#endif
            else {
                // Each full-compatible hold gets weight 3, each partial hold 2;
                // a partial pivot adds one unit. No per-child recursion.
                int fullHold=popcount(universal & ~(neighbors | (u128(1) << v)));
                cost=2*hold+fullHold+!isUniversal;
            }
            if(cost > bestCost) continue;
            int coverage=__builtin_popcount(crossNeighbors[v]&a);
            if(cost<bestCost ||
                (cost==bestCost && (deg>bestDegree ||
                 (deg==bestDegree && (isUniversal>bestUniversal ||
                  (isUniversal==bestUniversal && coverage>bestCoverage)))))) {
                best=v;bestCost=cost;bestDegree=deg;bestUniversal=isUniversal;bestCoverage=coverage;
                // Max-degree, universally compatible is globally optimal.
                if (deg==n-1 && isUniversal) break;
            }
        }
        return best;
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
        int v = chooseSupportPivot(candidates, a, p);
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
                    // Ordered support bits retain original-ID identity across layouts.
                    for(int v:support) { supportSignature ^= (u64)(graph.originalId[v]+1); supportSignature *= 1099511628211ULL; }
                    supportSignature ^= 0ULL; supportSignature *= 1099511628211ULL;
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
                    "--budget 16 --order high|low|peel|clique3|coloring --pivot degree|support-tie|optional-cost|hold-cost --layout input|degeneracy|reverse-degeneracy|coloring --seconds 10 --node-limit 0\n";
            return 1;
        }
        string mode = "adaptive", order = "clique3", pivot = "degree", layout = "input";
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
            else if (key == "--pivot") pivot = value;
            else if (key == "--layout") layout = value;
            else if (key == "--seconds") seconds = stod(value);
            else if (key == "--node-limit") nodeLimit = stoull(value);
            else throw runtime_error("unknown option: " + key);
        }
        if (mode != "direct" && mode != "transform" && mode != "adaptive" &&
            mode != "pure" && mode != "pure-root") throw runtime_error("unknown mode");
        if (order != "high" && order != "low" && order != "peel" && order != "clique3" && order != "coloring")
            throw runtime_error("unknown order");
        const vector<string> policies={"degree","support-tie","optional-cost","hold-cost"
#ifdef ENABLE_FILTERED_LOOKAHEAD
            ,"filtered-lookahead"
#endif
        };
        auto policy=find(policies.begin(),policies.end(),pivot);
        if(policy==policies.end()) throw runtime_error("unknown pivot policy");
        if(layout!="input" && layout!="degeneracy" && layout!="reverse-degeneracy" && layout!="coloring")
            throw runtime_error("unknown layout");
        if((mode=="pure" || mode=="pure-root") && pivot!="degree")
            throw runtime_error("support-aware policies require hybrid mode");
        auto graph = relabelGraph(readGraph(argv[1]),layout);
        Solver solver(graph, budget, order, mode, seconds, nodeLimit,policy-policies.begin());
        solver.run();
        cout << fixed << setprecision(4)
             << "status=" << (solver.timedOut ? "LIMIT" : "COMPLETE")
             << " n=" << graph.n << " m=" << graph.m << " mode=" << mode
             << " budget=" << budget << " order=" << order << " pivot=" << pivot << " layout=" << layout
             << " ms=" << solver.elapsedMs()
             << " nodes=" << solver.nodes << " leaves=" << solver.leaves
             << " support_signature=" << solver.supportSignature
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
