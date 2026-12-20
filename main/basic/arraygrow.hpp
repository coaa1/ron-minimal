// main/basic/arraygrow.hpp: the growth rule shared by every array and stack in the game.
//
// The original source kept this rule once, in its container templates (objectarray.h, stack.h). Its compiler
// inlined those templates into every caller, so the recovered code had the rule spelled out at each site. The
// sites now call these helpers again. They take any container with `size` and `increment` members (ArrayBaseMaster's
// arrays, Stack<T>), compile to the same code as the spelled-out form, and work the same on x86 and x64.
#pragma once

// Elements one growth step adds: `increment`, or the current size (doubling) when increment is negative.
template <class Container>
inline int grow_step(const Container &container)
{
    return container.increment < 0 ? container.size : container.increment;
}

// Elements to add so that `wanted` more fit: `wanted`, but never less than one growth step.
template <class Container>
inline int grow_amount(const Container &container, int wanted)
{
    const int step = grow_step(container);
    return wanted <= step ? step : wanted;
}
