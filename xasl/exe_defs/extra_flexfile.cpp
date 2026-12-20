// Hand-written (26 Nov 2026): the FlexFile methods xasl.dll's own code calls (main/basic/flexfile.cpp, basic.lib's
// flexfile.obj). The exe's linker dropped them (the exe tree's flexfile.cpp has three functions), so there is no exe
// block to copy; each body is written from xasl.dll's code (address in the comment).
// DEFINES: ??0FlexFile@@QAE@XZ ??1FlexFile@@QAE@XZ ?feof@FlexFile@@QBEHXZ ?fopen_s@FlexFile@@QAEHPB_W0@Z
// DEFINES: ?fread_s@FlexFile@@QAEIPAXIII@Z ?Ignore@FlexFile@@QAEXI@Z
#include "../../main/types/FlexFile.hpp"
#include <errno.h>
#include <stdio.h>
#include <string>

// 0x1004ffb0
FlexFile::FlexFile()
{
    m_errorNo = 0;
    m_file = 0;
    m_location = (eFileLocation)0;
}

// 0x10050180
FlexFile::~FlexFile()
{
    if (m_file)
        fclose(m_file);
}

// 0x10050080: the name goes through a std::wstring copy; the CRT's error code is kept and returned.
int FlexFile::fopen_s(const wchar_t *filename, const wchar_t *mode)
{
    std::wstring path(filename);
    m_errorNo = _wfopen_s(&m_file, path.c_str(), mode);
    return m_errorNo;
}

// 0x10050040: one element of elementSize bytes (the count argument is not read); errno is kept.
unsigned int FlexFile::fread_s(void *ptr, const unsigned int size, const unsigned int elementSize, const unsigned int)
{
    unsigned int got = ::fread_s(ptr, size, elementSize, 1, m_file);
    m_errorNo = errno;
    return got;
}

// 0x10050030
int FlexFile::feof() const
{
    return ::feof(m_file);
}

// 0x10050000
void FlexFile::Ignore(unsigned int bytes)
{
    if (!::feof(m_file))
        fseek(m_file, bytes, SEEK_CUR);
}
