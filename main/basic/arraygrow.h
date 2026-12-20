// main/basic/arraygrow.h: grow an array of pointers with its own element size (26 Nov 2026, x64 port).
// Not part of the PDB tree.
//
// The original build called ArrayBaseSimpleCopy<int>::increase_size on pointer arrays (PtrArray<T>, Array<T *>, ...):
// for 4-byte elements every instantiation compiles to the same code and the linker folded them, so the recovered
// source spelt the call through a reinterpret_cast to the int array. On x64 a pointer is 8 bytes and that call would
// allocate half the memory the array needs. array_grow calls the array's own ArrayBaseSimpleCopy<E>::increase_size:
// the same code as before on x86, the right size on x64.
#pragma once
#include <type_traits>
#include "../types/templates/ArrayBaseSimpleCopy.hpp"

template <class A>
inline int array_grow(A &array, int amount)
{
    typedef typename std::remove_pointer<decltype(array.list)>::type E;
    return array.ArrayBaseSimpleCopy<E>::increase_size(amount);
}
