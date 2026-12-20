// The three small Steamworks functions main/basic/Skybox_ModManager.cpp calls in this DLL. In the exe they sit in game
// files (DownloadingWorkingshopWin.cpp, steamgroupchatwin.cpp, gamespychatbase.cpp), whose includes would bring game
// code into the DLL. They are written here on the game's own declarations; no Steamworks SDK is needed.
// DEFINES: SteamUser(), CSteamID::CSteamID(unsigned __int64), CSteamID::operator==
#include "../../main/types/CSteamID.hpp"
#include "../../main/types/ISteamClient.hpp"
#include "../../main/types/ISteamUser.hpp"
#include <new>

extern "C" __declspec(dllimport) int __cdecl SteamAPI_GetHSteamUser();
extern "C" __declspec(dllimport) int __cdecl SteamAPI_GetHSteamPipe();
extern "C" __declspec(dllimport) void *__cdecl SteamInternal_CreateInterface(const char *version);
extern "C" __declspec(dllimport) void *__cdecl SteamInternal_ContextInit(void *block);

// Steam calls this with the block's data (here one ISteamUser pointer) whenever the API was initialised since last time.
static void __cdecl find_steam_user(void *data)
{
    ISteamUser *&user = *static_cast<ISteamUser **>(data);
    user = 0;
    const int pipe = SteamAPI_GetHSteamPipe();
    if (!pipe)
        return;
    ISteamClient *client = static_cast<ISteamClient *>(SteamInternal_CreateInterface("SteamClient017"));
    if (client)
        user = client->GetISteamUser(SteamAPI_GetHSteamUser(), pipe, "SteamUser019");
}

inline ISteamUser *SteamUser()
{
    // SteamInternal_ContextInit's block: the callback, Steam's counter, then the data
    static void *block[3] = { reinterpret_cast<void *>(&find_steam_user), 0, 0 };
    return *static_cast<ISteamUser **>(SteamInternal_ContextInit(block));
}

inline CSteamID::CSteamID(unsigned __int64 id) { m_steamid.m_unAll64Bits = id; }

inline bool CSteamID::operator==(const CSteamID &other) const
{
    return m_steamid.m_unAll64Bits == other.m_steamid.m_unAll64Bits;
}

// Never called: it uses each inline function with inlining off, so this object defines them for the DLL.
#pragma inline_depth(0)
bool xasl_exe_defs_emit_steam(void *p, const CSteamID &other, unsigned __int64 id)
{
    (void)SteamUser();
    CSteamID *a = new (p) CSteamID(id);
    return *a == other;
}
#pragma inline_depth()
