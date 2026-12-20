// Hand-written (26 Nov 2026): names CrossplayNetLib.dll's own code needs that no exe block gives it.
// - QLOC's Crossplay DTO members, inline in main\CPCLib\include (the ledger files them as library code, so the body
//   wave did not write them); each body is written from CrossplayNetLib.dll's code (address in the comment).
// - Log::say(const String &) and ObjectArray<String>'s constructor: the exe's copies sit in game.cpp, whose blocks
//   drag game code in (tools/d3dgl_exe_defs.py copied them into game_game.cpp, removed).
// DEFINES: ?GetUserId@UserDTO@DTO@User@Crossplay@@QBEABV?$basic_string@_WU?$char_traits@_W@std@@V?$allocator@_W@2@@std@@XZ
// DEFINES: ?GetUsername@UserDTO@DTO@User@Crossplay@@QBEABV?$basic_string@_WU?$char_traits@_W@std@@V?$allocator@_W@2@@std@@XZ
// DEFINES: ?GetPlatform@UserDTO@DTO@User@Crossplay@@QBEABV?$basic_string@_WU?$char_traits@_W@std@@V?$allocator@_W@2@@std@@XZ
// DEFINES: ?GetPlatformAccountId@UserDTO@DTO@User@Crossplay@@QBEABV?$basic_string@_WU?$char_traits@_W@std@@V?$allocator@_W@2@@std@@XZ
// DEFINES: ??0LobbyMemberDTO@DTO@Lobby@Crossplay@@QAE@ABV0123@@Z ??0TurnServerDTO@DTO@Lobby@Crossplay@@QAE@XZ
// DEFINES: ?GetMembers@LobbyDTO@DTO@Lobby@Crossplay@@QBEABV?$vector@VLobbyMemberDTO@DTO@Lobby@Crossplay@@V?$allocator@VLobbyMemberDTO@DTO@Lobby@Crossplay@@@std@@@std@@XZ
// DEFINES: ?say@Log@@QAEXABVString@@@Z ??0?$ObjectArray@VString@@@@QAE@XZ ??0UserDTO@DTO@User@Crossplay@@QAE@ABV0123@@Z
#include "../../main/types/Crossplay/User/DTO/UserDTO.hpp"
#include "../../main/types/Crossplay/Lobby/DTO/LobbyMemberDTO.hpp"
#include "../../main/types/Crossplay/Lobby/DTO/TurnServerDTO.hpp"
#include "../../main/types/Crossplay/Lobby/DTO/LobbyDTO.hpp"
#include "../../main/types/templates/ObjectArray/String-8641a5b9.hpp"
#include "../../main/types/Log.hpp"
#include "../../main/types/String.hpp"
#include "../../main/basic/str.hpp"

namespace Crossplay {
namespace User {
namespace DTO {
// 0x10014010: member-wise copy of the four strings
UserDTO::UserDTO(const UserDTO &other)
    : _userId(other._userId), _userName(other._userName), _platform(other._platform),
      _platformAccountId(other._platformAccountId) {}
// 0x100140e0
const std::wstring &UserDTO::GetUserId() const { return _userId; }
// 0x100140f0
const std::wstring &UserDTO::GetUsername() const { return _userName; }
// 0x10014100
const std::wstring &UserDTO::GetPlatform() const { return _platform; }
// 0x10014110
const std::wstring &UserDTO::GetPlatformAccountId() const { return _platformAccountId; }
}  // namespace DTO
}  // namespace User

namespace Lobby {
namespace DTO {
// 0x10014120: the base's copy, nothing of its own
LobbyMemberDTO::LobbyMemberDTO(const LobbyMemberDTO &other) : User::DTO::UserDTO(other) {}
// 0x10014420: three empty strings
TurnServerDTO::TurnServerDTO() {}
// 0x100145c0
const std::vector<LobbyMemberDTO> &LobbyDTO::GetMembers() const { return _members; }
}  // namespace DTO
}  // namespace Lobby
}  // namespace Crossplay

// riseofnations 0x0043c4c0 (game.cpp; log.h:193)
void Log::say(const String &message)
{
    say(message, EMPTY_STRING, 0, 0, 0, 0, 0, 0, 0, 0);  // slot 0x1c
}

// 0x1001f940: ArrayBase<String> empty (length, size, list, flags 0), increment -1
ObjectArray<String>::ObjectArray()
{
    length = 0;
    size = 0;
    increment = -1;
    list = 0;
    flags = 0;
}
