import json, collections
Q="/home/celes/inkling-evidence/quality/full3"
N=["fp8","nvfp4-f6","kivi5i4"]
R={n:{i["item_id"]:i for i in json.load(open(f"{Q}/{n}/results.json"))["items"] if i["test"]=="crossfile"} for n in N}
ids=sorted(R["fp8"], key=lambda x:(R["fp8"][x]["ctx"],x))
print("item               fp8  f6   k5i4 files decoy(fp8/f6/k5i4) finish(fp8/f6/k5i4)")
for i in ids:
    s=[R[n][i]["score"] for n in N]
    if min(s)<1:
        m=[R[n][i]["metrics"] for n in N]
        d="/".join(str(x.get("decoy_confusion")) for x in m)
        f="/".join(R[n][i]["finish_reason"] for n in N)
        print(f"{i:18s} {s[0]:.2f} {s[1]:.2f} {s[2]:.2f} {m[0].get('files')}     {d}   {f}")
for n in N:
    by=collections.defaultdict(list)
    for i in ids: by[R[n][i]["ctx"]//1024].append(R[n][i]["score"])
    print(n, {k: round(sum(v)/len(v),3) for k,v in sorted(by.items())})
both=[i for i in ids if R["nvfp4-f6"][i]["score"]<1 and R["kivi5i4"][i]["score"]<1 and R["fp8"][i]["score"]==1]
print("fail in both compressed but pass fp8:", len(both), both)
fl=collections.Counter(R["fp8"][i]["metrics"].get("files") for i in ids)
print("files distribution:", dict(fl))
