// main/game/scriptfuncaddr.h: the code address of a script handler, as ScriptFuncSet::add_new_func takes it.
// Written for the *FuncSet::init_funcs bodies that tools/table_gen.py generates; not part of the PDB tree.
#pragma once
#include <stddef.h>

// A pointer to a member function of a single-inheritance class is its code address (MSVC); the handlers are not
// virtual, so it is the function itself and not a vcall thunk.
template <class F>
inline intptr_t script_func_addr(F f)
{
    return *reinterpret_cast<intptr_t *>(&f);
}
