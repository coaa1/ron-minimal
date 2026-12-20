// Hand-written (26 Nov 2026): ArrayBaseSimpleCopy specializations of d3dgl-only types (or not in the exe tree) that
// the DLL's objects call. In d3dgl.dll /OPT:ICF folded each into one copy of the family body, credited to
// main/basic/str.obj (0x10008570, ArrayBaseSimpleCopy<StringGuts *>), so no d3dgl file owns them; the body is the
// family's, as in the exe tree (main/game/gamemain.cpp, ArrayBaseSimpleCopy<unsigned long>::increase_size).
// (ArrayBaseSimpleCopy<SectionGrade> is inline in main/sgl/sgl.cpp, which uses it.)
// DEFINES: ?increase_size@?$ArrayBaseSimpleCopy@PAUContributionType@@@@UAEHH@Z ?increase_size@?$ArrayBaseSimpleCopy@N@@UAEHH@Z
#include "../main/types/templates/ArrayBaseSimpleCopy/ContributionType-0903d041.hpp"
#include "../main/types/templates/ArrayBaseSimpleCopy/double-55c684a2.hpp"
#include <string.h>

#define ARRAY_INCREASE_SIZE(T)                                          \
    int ArrayBaseSimpleCopy<T>::increase_size(int amount)               \
    {                                                                   \
        if (amount == 0) {                                              \
            if (size == 0)                                              \
                return 0;                                               \
        } else if (amount < 0)                                          \
            amount = size ? size : 4;                                   \
        T *new_list = new T[size + amount];                             \
        size += amount;                                                 \
        if (list && length) {                                           \
            memcpy(new_list, list, length * sizeof(T));                 \
            delete[] list;                                              \
        }                                                               \
        list = new_list;                                                \
        if (flags & 0x80)                                               \
            length = size;                                              \
        return 0;                                                       \
    }

ARRAY_INCREASE_SIZE(ContributionType *)
ARRAY_INCREASE_SIZE(double)
