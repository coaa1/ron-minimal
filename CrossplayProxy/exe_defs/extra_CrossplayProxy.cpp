// Hand-written (27 Nov 2026): QLOC's Crossplay DTO special members that CrossplayProxy.dll's own code calls from more
// than one file. The original headers (CrossplayInterface\user\user.h, lobby\LobbyMemberDTO.h, Lobby\TurnServerDTO.h)
// declare them (the PDB lists them as declared members, not compiler-generated ones) and LTCG inlined every use, so the
// ledger has no out-of-line copy. Some files carry `inline` copies in their prologues (CrossplayLobbiesManager.cpp,
// crossplayproxy.cpp); a template instantiated in another file (std::vector<LobbyMemberDTO>::_Assign_counted_range,
// LobbyDTO's copy and assignment) still needs one external definition, which this file gives.
// Each body is the member-wise copy the inlined code performs (CrossplayNetLib.dll keeps out-of-line copies of the
// same QLOC headers: UserDTO copy 0x10014010, LobbyMemberDTO copy 0x10014120, TurnServerDTO::operator= in its exe
// tree's game.cpp copy).
// DEFINES: ??0UserDTO@DTO@User@Crossplay@@QAE@ABV0123@@Z ??0LobbyMemberDTO@DTO@Lobby@Crossplay@@QAE@ABV0123@@Z
// DEFINES: ??4LobbyMemberDTO@DTO@Lobby@Crossplay@@QAEAAV0123@ABV0123@@Z ??0TurnServerDTO@DTO@Lobby@Crossplay@@QAE@ABV0123@@Z
// DEFINES: ??4TurnServerDTO@DTO@Lobby@Crossplay@@QAEAAV0123@ABV0123@@Z ??4TurnServerDTO@DTO@Lobby@Crossplay@@QAEAAV0123@$$QAV0123@@Z
// Two more declared members with no out-of-line copy, for the same reason (ICrossplayPlayer's virtual destructor is
// crossplayproxy.cpp's, where the interface's vtable is emitted):
// - NetworkFSM's destructor: members only (inlined into std::_Ref_count<NetworkFSM>::_Destroy 0x1002d0c0 and
//   _Temporary_owner<NetworkFSM>'s destructor 0x1002d110: the callback queue, the current state, the callbacks, the data);
// - PlayfabLobbyMember::operator< (PlayfabLobby.cpp has the same body inline; QlocPFMultiplayer.cpp's set needs it).
// DEFINES: ??1NetworkFSM@CrossplayProxy@@QAE@XZ
// DEFINES: ??MPlayfabLobbyMember@CrossplayProxy@@QBE_NABV01@@Z
#include "../main/types/Crossplay/User/DTO/UserDTO.hpp"
#include "../main/types/Crossplay/Lobby/DTO/LobbyMemberDTO.hpp"
#include "../main/types/Crossplay/Lobby/DTO/TurnServerDTO.hpp"
#include "../main/types/CrossplayProxy/NetworkFSM.hpp"
#include "../main/types/CrossplayProxy/AbstractNetworkState.hpp"
#include "../main/types/CrossplayProxy/PlayfabLobbyMember.hpp"

namespace Crossplay {
namespace User {
namespace DTO {
// member-wise copy of the four strings
UserDTO::UserDTO(const UserDTO &other)
    : _userId(other._userId), _userName(other._userName), _platform(other._platform),
      _platformAccountId(other._platformAccountId) {}
}  // namespace DTO
}  // namespace User

namespace Lobby {
namespace DTO {
// the base's copy, nothing of its own
LobbyMemberDTO::LobbyMemberDTO(const LobbyMemberDTO &other) : User::DTO::UserDTO(other) {}

LobbyMemberDTO &LobbyMemberDTO::operator=(const LobbyMemberDTO &other)
{
    User::DTO::UserDTO::operator=(other);
    return *this;
}

TurnServerDTO::TurnServerDTO(const TurnServerDTO &other)
    : _address(other._address), _userName(other._userName), _password(other._password) {}

TurnServerDTO &TurnServerDTO::operator=(const TurnServerDTO &other)
{
    if (this != &other) {
        _address = other._address;
        _userName = other._userName;
        _password = other._password;
    }
    return *this;
}

TurnServerDTO &TurnServerDTO::operator=(TurnServerDTO &&other)
{
    _address = std::move(other._address);
    _userName = std::move(other._userName);
    _password = std::move(other._password);
    return *this;
}
}  // namespace DTO
}  // namespace Lobby
}  // namespace Crossplay

namespace CrossplayProxy {
NetworkFSM::~NetworkFSM() {}

bool PlayfabLobbyMember::operator<(const PlayfabLobbyMember &other) const
{
    return m_playfabId < other.m_playfabId;
}
}  // namespace CrossplayProxy
