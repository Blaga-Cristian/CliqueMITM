// Standalone support-structure diagnostic: no support table or exterior search.
#define main ordering_solver_main
#ifdef DESCRIBE_WIDE
#include "pivot_mitm_ordering_wide.cpp"
using M=Mask;
#else
#include "pivot_mitm_ordering.cpp"
using M=u128;
#endif
#undef main
u64 edges(const Graph& g,M s){
    u64 sum=0;
    for(auto m=s;m;){int v=firstBit(m);m^=M(1)<<v;sum+=popcount(g.adj[v]&s);}
    return sum/2;
}
u64 countCliques(const Graph& g,M c) {
    if(!c)return 1;
    int pivot=-1,degree=-1;
    for(auto m=c;m;){int v=firstBit(m);m^=M(1)<<v;int d=popcount(c&g.adj[v]);if(d>degree){pivot=v;degree=d;}}
    if(degree==popcount(c)-1) {
        // Only pivot v is universal, not necessarily the complete graph.
        return 2*countCliques(g,c&g.adj[pivot]);
    }
    u64 answer=2*countCliques(g,c&g.adj[pivot]);
    auto hold=c & ~(g.adj[pivot] | (M(1)<<pivot));
    while(hold){int v=firstBit(hold);auto b=M(1)<<v;hold^=b;c^=b;answer+=countCliques(g,c&g.adj[v]);}
    return answer;
}
int main(int argc,char** argv){
    if(argc!=4)return 2;
    Graph g=readGraph(argv[1]);int budget=stoi(argv[2]);string order=argv[3];
    Solver s(g,budget,order,"adaptive",0,0,0);
    int block=0;u64 signature=14695981039346656037ULL;
    while(popcount(s.remaining)>budget){
        auto support=s.chooseSupport();M b=0;
        for(int v:support){b|=M(1)<<v;signature^=u64(g.originalId[v]+1);signature*=1099511628211ULL;}
        signature*=1099511628211ULL;
        M u=s.remaining&~b;
        int full=0,zero=0,cross=0;
        set<u32> patterns;
        for(auto scan=u;scan;){int v=firstBit(scan);scan^=M(1)<<v;u32 mask=0;for(int i=0;i<(int)support.size();++i) if(g.adj[v]&(M(1)<<support[i]))mask|=1U<<i;
            cross+=__builtin_popcount(mask);full+=mask==((1U<<support.size())-1);zero+=mask==0;patterns.insert(mask);}
        cout << ++block << "," << popcount(s.remaining) << "," << support.size() << "," << popcount(u) << "," << edges(g,b) << "," << countCliques(g,b) << "," << edges(g,u) << "," << cross << "," << full << "," << zero << "," << patterns.size() << "," << signature << ",";
        for(int v:support)cout<<g.originalId[v]<<";";
        cout<<"\n";
        s.remaining=u;
    }
}
