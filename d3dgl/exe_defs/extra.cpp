// Hand-written (26 Nov 2026): names the shared basic library needs in d3dgl.dll that the exe tree has no block for.
// The exe's linker dropped them (unused there, /OPT:REF) or folded them into a sibling (/OPT:ICF), so the recovered
// exe tree has no copy for tools/d3dgl_exe_defs.py to take. Each body is written from d3dgl.dll's own code (address
// in the comment) after its exe-tree sibling.
// DEFINES: ??1Color@@QAE@XZ ??YString@@QAEAAV0@J@Z ?get_element_hex@XMLNode@@QBEKABVString@@H@Z ?increase_size@?$SimpleArray@M@@UAEHH@Z
// DEFINES: ?say@Log@@QAEXABVString@@@Z ??1?$ObjectArray@VXMLElement@@@@QAE@XZ ?clean@?$PtrArray@VStringListEntry@@@@QAEXXZ
#include "../../main/types/Color.hpp"
#include "../../main/types/templates/ObjectArray/XMLElement-4779cc6b.hpp"
#include "../../main/types/Log.hpp"
#include "../../main/basic/str.hpp"
#include "../../main/types/String.hpp"
#include "../../main/types/StringGuts.hpp"
#include "../../main/types/XML.hpp"
#include "../../main/types/XMLElement.hpp"
#include "../../main/types/templates/SimpleArray/float-20c2f80f.hpp"
#include "../../main/types/templates/PtrArray/StringListEntry-8a08225f.hpp"
#include "../../main/types/StringListEntry.hpp"
#include <stdlib.h>
#include <string.h>

// Folded by /OPT:ICF into an empty function in both binaries: Color has no resources.
Color::~Color()
{
}

// d3dgl 0x10007720, str.obj. The exe has the unsigned long overload (main/basic/str.cpp 0x00a1bbc0); this is the same
// with the signed conversion. reinit(int) is inline in str.cpp only: the two-argument call it makes, as the DLL's.
String &String::operator+=(long n)
{
    _ltow_s(n, buff, 1024, 10);
    int len = wcslen(buff);
    int l = length();
    if (!reinit(l + len, -1))
        wcscpy_s((wchar_t *)str() + l, data->capacity - l + 1, buff);
    return *this;
}

// d3dgl 0x100ad930, xml.obj. As XMLNode::get_element_num (main/basic/xml.cpp): the element's text read as hex from
// offset 0; the second argument is not read (ret 8 pops both).
unsigned long XMLNode::get_element_hex(const String &tag, int force) const
{
    XMLElement element;
    element = get_element(tag, 0, 0);
    String text;
    text = element.get_text();
    return text.hex(0);
}

// The exe's copy is in main/game/game.cpp (0x0043c4c0), whose includes bring game code into the DLL; the body is
// that block's, unchanged: the full overload with no arguments.
void Log::say(const String &message)
{
    say(message, EMPTY_STRING, 0, 0, 0, 0, 0, 0, 0, 0); // slot 0x1c
}

// Inline in main/basic/stringlist.cpp's prologue, so only an object that uses it has a copy (the exe's is in a bulk
// unit); the same inline definition, used below with inlining off so this object defines it.
inline ObjectArray<XMLElement>::~ObjectArray()
{
    close();
}

#pragma inline_depth(0)
void d3dgl_exe_defs_emit_extra(void *p)
{
    static_cast<ObjectArray<XMLElement> *>(p)->ObjectArray<XMLElement>::~ObjectArray();
}
#pragma inline_depth()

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

// main/basic/stringlist.cpp calls it; the exe's body is in main/types/templates/PtrArray/
// StringListEntry-8a08225f.emit.bodies.hpp (tools/elem_bodies.py, included by its exe owner only). The same body.
void PtrArray<StringListEntry>::clean()
{
    for (int i = 0; i < length; ++i) {
        if (list[i]) {
            // Array deletion is intentional, including the array cookie/destructor walk.
            delete[] list[i];
            // Reload list after destruction: a destructor may have changed the array.
            list[i] = 0;
        }
    }
    length = 0;
}
