// Hand-written (26 Nov 2026): names the shared basic library needs in xasl.dll that the exe tree has no block for
// (the exe's linker folded them into a sibling with /OPT:ICF). As d3dgl/exe_defs/extra.cpp and dssl/exe_defs/extra.cpp (the same bodies).
// DEFINES: ?increase_size@?$SimpleArray@M@@UAEHH@Z ??0?$SimpleArray@K@@QAE@XZ ??1?$SimpleArray@K@@QAE@XZ
// DEFINES: ??1?$ObjectArray@VXMLElement@@@@QAE@XZ ?init@?$ObjectArray@VString@@@@QAEHHH@Z ?clean@?$PtrArray@VStringListEntry@@@@QAEXXZ
// DEFINES: ?increase_size@?$SimpleArray@K@@UAEHH@Z ?increase_size@?$ArrayBaseSimpleCopy@K@@UAEHH@Z ?close@?$ObjectArray@VXMLElement@@@@QAEXXZ
#include "../../main/types/templates/SimpleArray/float-20c2f80f.hpp"
#include "../../main/types/templates/SimpleArray/unsigned_long-7691754f.hpp"
#include "../../main/types/templates/ObjectArray/XMLElement-4779cc6b.hpp"
#include "../../main/types/templates/ObjectArray/String-8641a5b9.hpp"
#include "../../main/types/templates/PtrArray/StringListEntry-8a08225f.hpp"
#include "../../main/basic/str.hpp"
#include "../../main/types/String.hpp"
#include "../../main/types/StringGuts.hpp"
#include "../../main/types/XML.hpp"
#include "../../main/types/XMLElement.hpp"
#include "../../main/types/StringListEntry.hpp"
#include "../../main/types/templates/ArrayBaseSimpleCopy/unsigned_long-22bee683.hpp"
#include <new>
#include <stdlib.h>
#include <string.h>

// Folded by /OPT:ICF with SimpleArray<int>::increase_size (main/game/gamemain.cpp 0x004220e0): the same body for float.
int SimpleArray<float>::increase_size(int amount)
{
    if (amount == 0)
        return 0;
    if (amount < 0)
        amount = size ? size : 4;
    float *new_list = new float[size + amount];
    size += amount;
    if (list) {
        memcpy(new_list, list, length * sizeof(float));
        delete[] list;
    }
    list = new_list;
    if (flags & 0x80)
        length = size;
    return 0;
}

// Inline in the prologues of the exe files that use them (main/bighuge/animmgr.cpp, main/game/Borders.cpp); the same
// bodies, used below with inlining off so this object defines them.
inline SimpleArray<unsigned long>::SimpleArray()
{
    list = 0;
    size = 0;
    length = 0;
    flags = 0;
}

inline SimpleArray<unsigned long>::~SimpleArray()
{
    if (list)
        free(list);
    list = 0;
    size = 0;
    length = 0;
    flags = 0;
}

// Inline in main/basic/stringlist.cpp's prologue (as d3dgl/exe_defs/extra.cpp).
inline ObjectArray<XMLElement>::~ObjectArray()
{
    close();
}

#pragma inline_depth(0)
void xasl_exe_defs_emit_extra(void *p)
{
    new (p) SimpleArray<unsigned long>;
    static_cast<SimpleArray<unsigned long> *>(p)->SimpleArray<unsigned long>::~SimpleArray();
    static_cast<ObjectArray<XMLElement> *>(p)->ObjectArray<XMLElement>::~ObjectArray();
}
#pragma inline_depth()

// The exe's body (main/game/map.cpp 0x0047ace0, ObjectArray<String>::init(int, int)); the DLL inlined it into
// ObjectArray<String>::init(), whose exe-tree copy calls it.
int ObjectArray<String>::init(int n, int)
{
    delete[] list;
    size = n;
    if (n > 0)
    {
        unsigned int bytes = n <= (0xFFFFFFFFu - sizeof(unsigned int)) / sizeof(String)
            ? static_cast<unsigned int>(n) * sizeof(String) + sizeof(unsigned int)
            : 0xFFFFFFFFu;
        void* memory = malloc(bytes);
        if (memory)
            list = new (memory) String[n];
        else
            list = 0;
    }
    return 0;
}

// main/basic/stringlist.cpp calls it; the exe's body is in main/types/templates/PtrArray/
// StringListEntry-8a08225f.emit.bodies.hpp (included by its exe owner only). The same body (as d3dgl's extra.cpp).
void PtrArray<StringListEntry>::clean()
{
    for (int i = 0; i < length; ++i) {
        if (list[i]) {
            delete[] list[i];
            list[i] = 0;
        }
    }
    length = 0;
}

// The exe's bodies (main/game/gamemain.cpp SimpleArray<unsigned long> and ArrayBaseSimpleCopy<unsigned long>
// increase_size, main/game/steamgroupchatwin.cpp ObjectArray<XMLElement>::close): the copies above need them.
int SimpleArray<unsigned long>::increase_size(int amount)
{
    if (amount == 0)
        return 0;
    if (amount < 0)
        amount = size ? size : 4;
    unsigned long *new_list = new unsigned long[size + amount];
    size += amount;
    if (list) {
        memcpy(new_list, list, length * sizeof(unsigned long));
        delete[] list;
    }
    list = new_list;
    if (flags & 0x80)
        length = size;
    return 0;
}

int ArrayBaseSimpleCopy<unsigned long>::increase_size(int amount)
{
    if (amount == 0) {
        if (size == 0)
            return 0;
    } else if (amount < 0)
        amount = size ? size : 4;
    unsigned long *new_list = new unsigned long[size + amount];
    size += amount;
    if (list && length) {
        memcpy(new_list, list, length * sizeof(unsigned long));
        delete[] list;
    }
    list = new_list;
    if (flags & 0x80)
        length = size;
    return 0;
}

void ObjectArray<XMLElement>::close()
{
    if (list)
        delete[] list;
    list = 0;
    size = 0;
    length = 0;
    flags = 0;
}
