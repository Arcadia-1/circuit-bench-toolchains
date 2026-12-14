/* Exercise the checkout's device-list loop and hash table with no layout. */
#include <stdlib.h>
#include "headers.inc"
#undef malloc
#undef free

static int live, attempts, expansions, errors, failures, remap;
static ExtDevice model, replacement;
static ExtStyle style;
ExtStyle *ExtCurStyle = &style;
TileTypeBitMask ResTermTypesBitMask, ResSubTypesBitMask;

/* Count all allocations from both the loop and Magic's utils/hash.c. */
void *mallocMagicLegacy(size_t size)
{
    void *p = malloc(size);
    assert(p);
    live++;
    return p;
}

void freeMagicLegacy(void *p)
{
    assert(p && live > 0);
    live--;
    free(p);
}

/* Mock the two tree callbacks. Lookup can fail or correct the layer type. */
enum { FIND_DEVICE, EXPAND_DEVICE };
static int visit(SearchContext *scx, int op, ResDevTile *tile)
{
    if (op == EXPAND_DEVICE) {
        expansions++;
        assert(tile->area.r_xbot == scx->scx_area.r_xbot);
        return 0;
    }
    attempts++;
    if (failures > 0) {
        failures--;
        return 0;
    }
    tile->area = scx->scx_area;
    if (remap)
        tile->type = 7;
    return 1;
}

#define resMakeDevFunc FIND_DEVICE
#define resExpandDevFunc EXPAND_DEVICE
#define DBTreeSrTiles(s, mask, flags, func, data) visit(s, func, (ResDevTile *)(data))
#define TxError(...) (errors++)

static int run(ResExtNode *node)
{
    int result;
    SearchContext scx = {0};
    TileTypeBitMask tMask;
    ResDevTile *DevTiles, *thisDev;
    devPtr *tptr;
    HashEntry *he;
    HashTable seenDevices;

    attempts = expansions = errors = 0;
#include "loop.inc"

    /* At this point the temporary hash table must already be gone. */
    assert(live == expansions);
    int total = 0;
    while (DevTiles) {
        thisDev = DevTiles;
        DevTiles = thisDev->nextDev;
        assert(thisDev->devptr == (remap ? &replacement : &model));
        total++;
        freeMagic(thisDev);
    }
    assert(live == 0 && total == expansions);
    return total;
}

enum { N = 256 };
static RDev devices[N];
static devPtr entries[3 * N], original[3 * N];

/* Keep model, layer and coordinates identical. Only RDev identity differs.
 * Interleave terminals so that repeated devices need not be adjacent. */
static void check(int count, int reps, int fail, int first, int second)
{
    int terms[] = {first, second, RT_GATE};
    ResExtNode net = {0};
    int n = count * reps;
    for (int i = 0; i < n; i++) {
        entries[i].thisDev = &devices[i % count];
        entries[i].terminal = terms[i / count];
        entries[i].nextDev = i + 1 < n ? &entries[i + 1] : NULL;
    }
    net.devices = n ? entries : NULL;
    memcpy(original, entries, sizeof(entries));
    failures = fail;
    int records = run(&net);
#ifdef EXPECT_DUPLICATES
    int expected = n - fail;
#else
    /* Failure cases use one device, with either one retry or all misses. */
    int expected = fail == n ? 0 : count;
#endif
    if (records != expected) {
        fprintf(stderr, "devices=%d terminals=%d misses=%d expected_records=%d got=%d\n",
                count, n, fail, expected, records);
        exit(1);
    }
    assert(attempts == records + fail && errors == fail && failures == 0);
    assert(net.devices == (n ? entries : NULL));
    assert(memcmp(entries, original, sizeof(entries)) == 0);
    if (records) {
        assert(TTMaskHasType(&ResTermTypesBitMask, 4));
        assert(TTMaskHasType(&ResSubTypesBitMask, 6));
        assert(!TTMaskHasType(&ResSubTypesBitMask, TT_SPACE));
    }
}

int main(void)
{
    static TileTypeBitMask masks[2];
    TTMaskSetOnlyType(&masks[0], 4);
    model.exts_deviceSDTypes = masks;
    model.exts_deviceName = "fixture";
    TTMaskSetOnlyType(&model.exts_deviceSubstrateTypes, 6);
    TTMaskSetType(&model.exts_deviceSubstrateTypes, TT_SPACE);
    replacement = model;
    style.exts_device[7] = &replacement;
    for (int i = 0; i < N; i++) {
        devices[i].rs_ttype = 5;
        devices[i].rs_devptr = &model;
    }

    check(0, 1, 0, RT_TERM, RT_SUBS);
    check(1, 1, 0, RT_TERM, RT_SUBS);
    check(1, 2, 0, RT_TERM, RT_SUBS);
    check(1, 2, 0, RT_GATE, RT_TERM + 1); /* same device on another net */
    check(2, 2, 0, RT_TERM, RT_SUBS);
    check(1, 3, 1, RT_TERM, RT_SUBS);
    check(1, 2, 2, RT_TERM, RT_SUBS);
    check(N, 3, 0, RT_TERM, RT_SUBS);     /* force hash growth */
    remap = 1;
    check(1, 2, 0, RT_TERM, RT_SUBS);
    assert(devices[0].rs_devptr == &replacement && devices[0].rs_ttype == 7);

#ifdef EXPECT_DUPLICATES
    puts("PASS baseline: 2 tied terminals made 2 records (9 cases)");
#else
    puts("PASS candidate: 2 tied terminals made 1 record (9 cases)");
#endif
    return 0;
}
