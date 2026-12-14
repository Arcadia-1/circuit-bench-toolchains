/* Run the actual callbacks with synthetic types, planes and device records. */
#include <assert.h>
#include <stdlib.h>
#include "headers.inc"
#undef free
#undef malloc

enum { ID = 14, WIN, METAL, OTHERMAT, T1, T2 };
enum { IP = 7, WP, MP };
int DBNumTypes = 22, DBNumPlanes = 11, DBTypePlaneTbl[TT_MAXTYPES];
TileTypeBitMask DBConnectTbl[NT], DBAllTypeBits;
PlaneMask DBAllConnPlanes[NT];
static ExtStyle style;
ExtStyle *ExtCurStyle = &style;
resNode *ResNodeQueue;

static HashEntry slot;
static HashTable table;
static const char *key;
static Tile *paint[NP][3];
static Plane planes[NP];
static CellDef cell;
static int contact, interrupt, calls, allocs;
static TileTypeBitMask masks[3];
static ExtDevice model;
static resDevice device;
static resNode *terms[4];

void *mallocMagicLegacy(size_t n)
{
    allocs++;
    return malloc(n);
}

void freeMagicLegacy(void *x)
{
    assert(x && allocs > 0);
    allocs--;
    free(x);
}

void TiToRect(const Tile *t, Rect *r)
{
    TITORECT(t, r);
}

/* Each fixture can register at most one conductor tile. */
HashEntry *HashFind(HashTable *h, const char *k)
{
    assert(h == &table && (!key || key == k));
    key = k;
    return &slot;
}

HashEntry *HashLookOnly(HashTable *h, const char *k)
{
    assert(h == &table);
    return key == k ? &slot : NULL;
}

bool DBIsContact(TileType t)
{
    return contact == t;
}

int DBSrPaintArea(Tile *hint, Plane *p, Rect *box, TileTypeBitMask *mask,
                  int (*f)(), ClientData data)
{
    (void)hint;
    if (++calls == interrupt) return 1;
    for (int j = 0; j < 3; j++)
    {
        Tile *t = paint[p - planes][j];
        if (!t || !TTMaskHasType(mask, TiGetType(t))) continue;
        Rect bounds;
        TiToRect(t, &bounds);
        if (GEO_OVERLAP(box, &bounds) && f(t, 0, data)) return 1;
    }
    return 0;
}

#define ResNewSubDevice(...) assert(!"unexpected substrate registration")
#define ResNewTermDevice(...) assert(!"unexpected SD registration")
#include "callbacks.inc"

static void initgate(ResDevTile *thisDev, devPtr *tptr, ResExtNode *node)
{
#include "initgate.inc"
}

static void schedule(ResDevTile *TileList, TileType tt, resDevice *rd,
                     CellDef *Def, HashTable *devNodeTable)
{
#include "schedule.inc"
}

static void dispatch(Tile *tile, HashTable *devNodeTable)
{
    HashEntry *he;
    int xj, yj;
#include "dispatch.inc"
}

static void direct(Tile *tile)
{
    TileType t1 = TiGetTypeExact(tile);
    resInfo *tstructs = (resInfo *)TiGetClientPTR(tile);
#include "direct.inc"
}

typedef struct {
    Tile tile, right, top;
    resInfo ri;
} MockTile;

static MockTile id, win, met, second, fragment, third;

static Tile *rect(MockTile *m, int type, int x, int y, int r, int top)
{
    memset(m, 0, sizeof(*m));
    Tile *t = &m->tile;
    TR(t) = &m->right;
    RT(t) = &m->top;
    LEFT(t) = x;
    RIGHT(t) = r;
    BOTTOM(t) = y;
    TOP(t) = top;
    TiSetBody(t, type);
    TiSetClientPTR(t, &m->ri);
    return t;
}

static void conn(int a, int b)
{
    TTMaskSetType(&DBConnectTbl[a], b);
    TTMaskSetType(&DBConnectTbl[b], a);
    TTMaskSetType(&style.exts_nodeConn[a], b);
    TTMaskSetType(&style.exts_nodeConn[b], a);
}

/* One rectangular device, one window, one enclosing conductor. */
static void setup(void)
{
    assert(!allocs);
    memset(&style, 0, sizeof(style));
    memset(masks, 0, sizeof(masks));
    memset(DBAllConnPlanes, 0, sizeof(DBAllConnPlanes));
    memset(DBConnectTbl, 0, sizeof(DBConnectTbl));
    memset(paint, 0, sizeof(paint));
    memset(terms, 0, sizeof(terms));
    memset(&slot, 0, sizeof(slot));
    memset(&device, 0, sizeof(device));
    memset(&model, 0, sizeof(model));
    key = NULL;
    contact = -1;
    interrupt = calls = 0;
    ResNodeQueue = NULL;
    TTMaskZero(&DBAllTypeBits);
    TTMaskCom(&DBAllTypeBits);
    for (int i = 0; i < NP; i++) cell.cd_planes[i] = &planes[i];
    DBTypePlaneTbl[ID] = IP;
    DBTypePlaneTbl[WIN] = WP;
    DBTypePlaneTbl[METAL] = MP;
    DBAllConnPlanes[ID] = PlaneNumToMaskBit(WP);
    DBAllConnPlanes[WIN] = PlaneNumToMaskBit(MP) | PlaneNumToMaskBit(IP);
    conn(ID, ID);
    conn(ID, WIN);
    conn(WIN, WIN);
    conn(WIN, METAL);
    TTMaskSetType(&style.exts_deviceMask, ID);
    TTMaskSetType(&style.exts_deviceConn[ID], ID);
    style.exts_typeToResistClass[ID] = style.exts_typeToResistClass[WIN] = -1;
    style.exts_sheetResist[METAL] = 110;
    TTMaskSetOnlyType(&model.exts_deviceSubstrateTypes, TT_SPACE);
    model.exts_deviceClass = DEV_MSUBCKT;
    model.exts_deviceSDTypes = masks;
    model.exts_deviceSDCount = 2;
    TTMaskSetOnlyType(&masks[0], T1);
    TTMaskSetOnlyType(&masks[1], T2);
    device.rd_devptr = &model;
    device.rd_terminals = terms;
    device.rd_nterms = 4;

    paint[IP][0] = rect(&id, ID, -203, -494, 203, 196);
    id.ri.deviceList = &device;
    id.ri.ri_status = RES_TILE_DEV;
    TiToRect(&id.tile, &device.rd_bounds);
    paint[WP][0] = rect(&win, WIN, -152, -244, 152, -212);
    paint[MP][0] = rect(&met, METAL, -196, -256, 196, -200);
    planes[MP].pl_hint = &met.tile;
}

/* Test gaps by explicitly painting a space tile, as in Magic's plane. */
static void fracture(int other)
{
    paint[MP][0] = rect(&met, METAL, -28, -256, 28, -200);
    paint[MP][1] = rect(&fragment, other, -196, -256, -28, -200);
    paint[MP][2] = rect(&third, METAL, 28, -256, 196, -200);
}

static void release_gate(MockTile *m)
{
    freeMagic(m->ri.breakList);
    freeMagic(ResNodeQueue->rn_te);
    freeMagic(ResNodeQueue);
    assert(!allocs);
}

static void run(int expected, int px, int py)
{
    ResDevTile dt = {.gateNet = TRUE};
    schedule(&dt, ID, &device, &cell, &table);
    if (!expected)
    {
        assert(!key && !allocs && !device.rd_gate);
        return;
    }
    assert(key == (const char *)&met.tile && allocs == 1);
    resDevTerm *rec = (resDevTerm *)HashGetValue(&slot);
    assert(rec && rec->rdt_term == RES_TERM_GATE && rec->rdt_tile == &id.tile);
    assert(rec->rdt_window == &win.tile && !rec->rdt_next);
    dispatch(&id.tile, &table);
    assert(!device.rd_gate);
    dispatch(&met.tile, &table);
    assert(!HashGetValue(&slot));
    assert(device.rd_gate && device.rd_gate == ResNodeQueue);
    assert(!device.rd_subs && !terms[2] && !terms[3]);
    assert(!id.ri.breakList && !win.ri.breakList);
    assert(ResNodeQueue->rn_te->te_thist == &device);
    assert(ResNodeQueue->rn_why == RES_NODE_JUNCTION);
    assert(met.ri.breakList && met.ri.breakList->br_this == ResNodeQueue);
    assert(met.ri.breakList->br_loc.p_x == px && met.ri.breakList->br_loc.p_y == py);
    direct(&id.tile);
    dispatch(&met.tile, &table);
    assert(!id.ri.breakList && allocs == 3 && !ResNodeQueue->rn_more);
    release_gate(&met);
}

#define REJECT(edit) do { setup(); edit; run(0, 0, 0); count++; } while (0)

static int test_rejections(void)
{
    int count = 0;
    REJECT(device.rd_devptr = NULL);
    REJECT(model.exts_deviceSDTypes = NULL);
    REJECT(TTMaskZero(&masks[0]));
    REJECT(TTMaskSetType(&model.exts_deviceSubstrateTypes, WIN));
    REJECT(TiSetClient(&win.tile, CLIENTDEFAULT));
    REJECT(DBAllConnPlanes[ID] |= PlaneNumToMaskBit(MP));
    REJECT(TTMaskClearType(&DBConnectTbl[METAL], WIN));
    REJECT(TTMaskClearType(&style.exts_nodeConn[METAL], WIN));
    REJECT(paint[WP][0] = NULL);
    REJECT(paint[WP][1] = rect(&second, WIN, 3, -100, 12, -80));
    REJECT(paint[WP][0] = rect(&win, WIN, -250, -244, 152, -212));
    REJECT(paint[WP][0] = rect(&win, WIN, -152, 196, 152, 240));
    REJECT(TiSetBody(&id.tile, ID | TT_DIAGONAL));
    REJECT(TiSetBody(&win.tile, WIN | TT_DIAGONAL));
    REJECT(TiSetBody(&met.tile, METAL | TT_DIAGONAL));
    REJECT(id.ri.deviceList = NULL);
    REJECT(TiSetClient(&id.tile, CLIENTDEFAULT));
    REJECT(TiSetClient(&met.tile, CLIENTDEFAULT));
    REJECT(contact = WIN);
    REJECT(contact = METAL);
    REJECT(contact = ID);
    REJECT(style.exts_sheetResist[METAL] = 0);
    REJECT(style.exts_typeToResistClass[WIN] = 0);
    REJECT(style.exts_typeToResistClass[ID] = 0);
    REJECT(TTMaskSetType(&style.exts_deviceMask, METAL));
    REJECT(TTMaskSetType(&style.exts_deviceMask, WIN));
    REJECT(TTMaskClearType(&style.exts_nodeConn[ID], WIN));
    REJECT(TTMaskClearType(&style.exts_nodeConn[WIN], ID));
    REJECT(TTMaskClearType(&style.exts_nodeConn[WIN], METAL));
    REJECT(TTMaskClearType(&DBConnectTbl[WIN], METAL));
    REJECT(DBAllConnPlanes[WIN] |= PlaneNumToMaskBit(10));
    REJECT(DBAllConnPlanes[WIN] = PlaneNumToMaskBit(IP));
    REJECT(DBAllConnPlanes[WIN] = PlaneNumToMaskBit(MP));
    REJECT(TiSetBody(&met.tile, TT_SPACE));
    REJECT(fracture(TT_SPACE));
    REJECT(fracture(OTHERMAT));
    REJECT(fracture(METAL | TT_DIAGONAL));
    REJECT(fracture(METAL); TiSetClient(&fragment.tile, CLIENTDEFAULT));
    REJECT(conn(ID, OTHERMAT));
    REJECT(conn(ID, TT_SPACE));
    REJECT(model.exts_deviceClass = DEV_MOSFET);
    REJECT(model.exts_deviceSDCount = 1);
    REJECT(TTMaskSetType(&masks[0], WIN));
    REJECT(masks[0] = masks[1]);
    REJECT(TTMaskZero(&masks[1]));
    REJECT(interrupt = 1);
    REJECT(interrupt = 2);
    REJECT(fracture(METAL); interrupt = 3);
    return count;
}

static void test_roles(void)
{
    setup();
    ResExtNode one = {0}, two = {0};
    ResExtNode *pins[] = {&one, &two, &one, &two};
    RDev d = {.rs_nterms = 4, .rs_terms = pins};
    devPtr dp = {.thisDev = &d, .terminal = RT_TERM};
    ResDevTile dt = {0};

    /* A tied SD terminal is encountered before the gate. */
    initgate(&dt, &dp, &one);
    assert(dt.gateNet);
    initgate(&dt, &dp, &two);
    assert(!dt.gateNet);

    /* An independent gate is eligible only on its own net. */
    pins[RT_TERM] = &two;
    dp.terminal = RT_GATE;
    initgate(&dt, &dp, &one);
    assert(dt.gateNet);
    dp.terminal = RT_TERM;
    initgate(&dt, &dp, &two);
    assert(!dt.gateNet);
    schedule(&dt, ID, &device, &cell, &table);
    assert(!key && !calls);
    d.rs_terms = NULL;
    initgate(&dt, &dp, &one);
    assert(!dt.gateNet);
    d.rs_terms = pins;
    d.rs_nterms = 0;
    initgate(&dt, &dp, &one);
    assert(!dt.gateNet);
    d.rs_nterms = 4;

    /* The second of four devices has its base on a separate net. */
    int seen = 0;
    for (int i = 0; i < 4; i++)
    {
        setup();
        pins[RT_GATE] = i == 1 ? &two : &one;
        initgate(&dt, &dp, &one);
        schedule(&dt, ID, &device, &cell, &table);
        if (key)
        {
            seen |= 1 << i;
            freeMagic(HashGetValue(&slot));
        }
        else assert(!calls);
    }
    assert(seen == 0xd);
}

static void test_direct_gate(void)
{
    setup();
    model.exts_deviceClass = DEV_MOSFET;
    direct(&id.tile);
    direct(&id.tile);
    assert(device.rd_gate == ResNodeQueue && !device.rd_subs && !met.ri.breakList);
    assert(id.ri.breakList->br_loc.p_x == 0 && id.ri.breakList->br_loc.p_y == -149);
    assert(!ResNodeQueue->rn_more && allocs == 3);
    release_gate(&id);
}

static void test_sd_window(void)
{
    setup();
    TileTypeBitMask mask;
    TTMaskSetOnlyType(&mask, WIN);
    resTermSearch sd = {.device = &device, .def = &cell, .mask = &mask,
                        .planes = PlaneNumToMaskBit(WP),
                        .matchedPart = &id.tile, .terminal = &win.tile};
    assert(!resWindowConductor(&sd));
    DBAllConnPlanes[WIN] = PlaneNumToMaskBit(MP);
    assert(resWindowConductor(&sd) == &met.tile);
    fracture(METAL);
    assert(!resWindowConductor(&sd));
}

int main(void)
{
    setup();
    run(1, 0, -228);
    setup();
    fracture(METAL);
    run(1, 0, -228);
    setup();
    rect(&win, WIN, -151, -243, 144, -212);
    run(1, -4, -228);

    int rejected = test_rejections();
    test_roles();
    test_direct_gate();
    test_sd_window();
    assert(!allocs);
    printf("PASS gate windows, terminal roles, direct gate and SD controls, "
           "%d rejections, %d live allocations\n", rejected, allocs);
    return 0;
}
