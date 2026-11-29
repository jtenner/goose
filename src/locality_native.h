// Linux x86-64 object inspection and placement. The same independently
// compiled payload and section plan feed both emitters.
#pragma once

#if defined(__linux__) && defined(__x86_64__)
#include <elf.h>
#include <unistd.h>

namespace goose {

struct LocalityElf {
    string bytes;
    Elf64_Ehdr header {};
    vector<Elf64_Shdr> sections;
    vector<Elf64_Sym> symbols;
    size_t symtab = 0;

    [[noreturn]] static void Invalid(string_view detail) {
        throw CompileError {cat("locality ELF: ", detail)};
    }
    string_view Slice(uint64_t offset, uint64_t size) const {
        if (offset > bytes.size() || size > bytes.size() - offset) Invalid("truncated file");
        return string_view(bytes).substr(offset, size);
    }
    template<typename T> T Read(uint64_t offset) const {
        T value;
        memcpy(&value, Slice(offset, sizeof(value)).data(), sizeof(value));
        return value;
    }
    template<typename T> vector<T> Table(uint64_t offset, uint64_t bytes, uint64_t entrysize) const {
        if (entrysize != sizeof(T) || bytes % sizeof(T)) Invalid("invalid table shape");
        auto data = Slice(offset, bytes);
        vector<T> result(data.size() / sizeof(T));
        if (!data.empty()) memcpy(result.data(), data.data(), data.size());
        return result;
    }
    explicit LocalityElf(const string &path) {
        if (!LoadFile(path, bytes)) Invalid("cannot read " + path);
        header = Read<Elf64_Ehdr>(0);
        if (memcmp(header.e_ident, ELFMAG, SELFMAG) || header.e_ident[EI_CLASS] != ELFCLASS64 ||
            header.e_ident[EI_DATA] != ELFDATA2LSB || header.e_machine != EM_X86_64 ||
            header.e_version != EV_CURRENT || header.e_ehsize != sizeof(header) ||
            !header.e_shnum || header.e_shstrndx >= header.e_shnum)
            Invalid("expected a little-endian x86-64 ELF with a section table");
        sections = Table<Elf64_Shdr>(header.e_shoff, header.e_shnum * sizeof(Elf64_Shdr), header.e_shentsize);
        for (size_t i = 1; i < sections.size(); i++) if (sections[i].sh_type == SHT_SYMTAB) {
            if (symtab) Invalid("multiple symbol tables");
            symtab = i;
            auto &s = sections[i];
            if (s.sh_link >= sections.size()) Invalid("invalid symbol string table");
            symbols = Table<Elf64_Sym>(s.sh_offset, s.sh_size, s.sh_entsize);
        }
        if (!symtab) Invalid("missing symbol table");
    }
    string_view Str(size_t section, uint64_t index) const {
        auto &s = sections.at(section);
        auto stringtable = Slice(s.sh_offset, s.sh_size);
        if (s.sh_type != SHT_STRTAB || index >= stringtable.size()) Invalid("invalid string offset");
        auto end = stringtable.find('\0', index);
        if (end == string_view::npos) Invalid("unterminated string");
        return stringtable.substr(index, end - index);
    }
    string_view Name(size_t i) const { return Str(header.e_shstrndx, sections.at(i).sh_name); }
    string_view Name(const Elf64_Sym &s) const { return Str(sections.at(symtab).sh_link, s.st_name); }
};

struct LocalityImage {
    struct Piece {
        string name;
        size_t section;
        int perm;
        uint64_t size, alignment, offset = 0;
        LocalityPlacement place;
        string bytes;
    };
    struct Range { int perm; uint64_t offset, size; };
    struct Symbol {
        string name, signature, native;
        uint64_t offset, size;
        int perm;
        bool function;
    };
    struct Relocation {
        uint64_t offset;
        int type;
        int64_t addend;
        bool external;
        uint64_t target;
        string symbol;
        uint64_t Width() const { return type == R_X86_64_64 ? 8 : 4; }
    };
    const LocalityGroup &group;
    string object, identity;
    vector<Piece> pieces;
    vector<Range> ranges;
    vector<Symbol> members;
    vector<Relocation> relocs;
    map<string, uint64_t> imports;   // Defined by the native object, in name order.
    uint64_t payload = 0, padding = 0, rounding = 0, image_size = 0, mapped_size = 0;
    bool mapped;

    [[noreturn]] void Fail(const string &msg) const { throw CompileError {cat("locality ", group.name, ": ", msg)}; }
    static uint64_t Align(uint64_t n, uint64_t alignment) { return (n + alignment - 1) & ~(alignment - 1); }
    static const char *Perm(int p) { return p == 0 ? "rx" : p == 1 ? "r" : "rw"; }
    static const char *RelocName(int type) {
        switch (type) {
            case R_X86_64_PC32: return "R_X86_64_PC32";
            case R_X86_64_PLT32: return "R_X86_64_PLT32";
            case R_X86_64_64: return "R_X86_64_64";
            default: return "unsupported";
        }
    }
    string Output(int perm) const { return cat(".", group.symbol, "_", Perm(perm)); }

    LocalityImage(const LocalityGroup &g, const string &file, bool relocatable)
        : group(g), object(file), mapped(relocatable) {
        LocalityElf elf(file);
        if (elf.header.e_type != ET_REL) Fail("expected an independent ELF relocatable object");
        map<size_t, const LocalityMember *> placed;
        vector<const Elf64_Sym *> found;
        for (auto &symbol : elf.symbols) {
            auto name = elf.Name(symbol);
            auto it = group.members.find(string(name));
            if (it == group.members.end()) continue;
            if (!symbol.st_size || symbol.st_value || symbol.st_shndx >= elf.sections.size() ||
                !symbol.st_shndx || !placed.emplace(symbol.st_shndx, &it->second).second)
                Fail("member has no independent section: " + string(name));
            found.push_back(&symbol);
        }
        if (found.size() != group.members.size()) Fail("native compiler did not retain all member symbols");
        set<string> sections;
        for (size_t i = 1; i < elf.sections.size(); i++) {
            auto &s = elf.sections[i];
            if (!(s.sh_flags & SHF_ALLOC) || !s.sh_size || s.sh_type == SHT_NOTE) continue;
            if ((s.sh_type != SHT_PROGBITS && s.sh_type != SHT_NOBITS) ||
                (s.sh_flags & (SHF_TLS | SHF_GROUP)) ||
                ((s.sh_flags & SHF_WRITE) && (s.sh_flags & SHF_EXECINSTR)))
                Fail("unsupported allocatable section: " + string(elf.Name(i)));
            auto name = string(elf.Name(i));
            if (!name.starts_with('.') || name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.$-") != string::npos ||
                !sections.insert(name).second) Fail("unsupported or duplicate section name: " + name);
            auto align = std::max<uint64_t>(1, s.sh_addralign);
            if (!LocalityProgram::PowerOfTwo(align) || align > group.page || s.sh_size >= INT32_MAX)
                Fail("section size or alignment exceeds placement limits: " + name);
            int perm = s.sh_flags & SHF_EXECINSTR ? 0 : s.sh_flags & SHF_WRITE ? 2 : 1;
            LocalityPlacement place;
            if (auto it = placed.find(i); it != placed.end()) place = it->second->placement;
            auto bytes = s.sh_type == SHT_NOBITS ? string() : string(elf.Slice(s.sh_offset, s.sh_size));
            pieces.push_back({name, i, perm, s.sh_size, align, 0, place, std::move(bytes)});
        }
        sort(pieces.begin(), pieces.end(), [](const auto &a, const auto &b) {
            return tie(a.perm, a.place.order, a.name) < tie(b.perm, b.place.order, b.name);
        });
        map<size_t, size_t> by_index;
        for (size_t i = 0; i < pieces.size(); i++) by_index.emplace(pieces[i].section, i);
        auto piece = [&](size_t section) -> Piece & {
            auto it = by_index.find(section);
            if (it == by_index.end()) Fail("relocation or symbol refers to an unsupported section");
            return pieces[it->second];
        };
        for (auto &s : elf.sections) {
            if (s.sh_type != SHT_RELA && s.sh_type != SHT_REL) continue;
            if (!by_index.count(s.sh_info)) continue; // Debug relocations are not in the image.
            if (s.sh_type != SHT_RELA || s.sh_link != elf.symtab) Fail("unsupported relocation table");
            auto &p = piece(s.sh_info);
            for (auto r : elf.Table<Elf64_Rela>(s.sh_offset, s.sh_size, s.sh_entsize)) {
                auto type = ELF64_R_TYPE(r.r_info), id = ELF64_R_SYM(r.r_info);
                if (type == R_X86_64_NONE) continue;
                if (id >= elf.symbols.size() ||
                    (type != R_X86_64_PC32 && type != R_X86_64_PLT32 && type != R_X86_64_64))
                    Fail(cat("unsupported native relocation ", type, " in ", p.name));
                auto &sym = elf.symbols[id];
                auto name = string(elf.Name(sym));
                if (sym.st_shndx == SHN_UNDEF) {
                    if (!group.imports.count(name)) Fail("undeclared object dependency: " + name);
                    if (mapped && type != R_X86_64_64 && (type != R_X86_64_PLT32 || r.r_addend != -4))
                        Fail("mapped PC-relative import must be a direct call or jump: " + name);
                    imports.try_emplace(name, 0);
                } else {
                    auto &target = piece(sym.st_shndx);
                    if (sym.st_value > target.size) Fail("invalid relocation target: " + name);
                }
            }
        }
        Place();
        for (auto *sym : found) {
            auto &p = piece(sym->st_shndx);
            auto native = string(elf.Name(*sym));
            auto &member = group.members.at(native);
            auto fn = ELF64_ST_TYPE(sym->st_info) == STT_FUNC;
            if (sym->st_size > p.size || fn != (p.perm == 0)) Fail("invalid member bounds or permissions: " + native);
            members.push_back({member.name, member.signature, native, p.offset, sym->st_size, p.perm, fn});
        }
        sort(members.begin(), members.end(), [](const auto &a, const auto &b) { return a.offset < b.offset; });
        for (auto &s : elf.sections) {
            if (s.sh_type != SHT_RELA || !by_index.count(s.sh_info)) continue;
            auto &p = piece(s.sh_info);
            for (auto r : elf.Table<Elf64_Rela>(s.sh_offset, s.sh_size, s.sh_entsize)) {
                int type = ELF64_R_TYPE(r.r_info);
                if (type == R_X86_64_NONE) continue;
                auto &sym = elf.symbols[ELF64_R_SYM(r.r_info)];
                auto external = sym.st_shndx == SHN_UNDEF;
                auto name = string(elf.Name(sym));
                auto target = external ? imports.at(name) : piece(sym.st_shndx).offset + sym.st_value;
                if (name.empty() && !external) name = piece(sym.st_shndx).name;
                Relocation relocation {p.offset + r.r_offset, type, r.r_addend, external, target, name};
                if (r.r_offset > p.bytes.size() || relocation.Width() > p.bytes.size() - r.r_offset)
                    Fail("relocation field outside initialized payload: " + p.name);
                if ((!external || mapped) && type != R_X86_64_64) {
                    auto delta = (__int128)target + r.r_addend - relocation.offset;
                    if (delta < INT32_MIN || delta > INT32_MAX) Fail("internal PC-relative relocation out of range");
                }
                relocs.push_back(std::move(relocation));
            }
        }
        sort(relocs.begin(), relocs.end(), [](auto &a, auto &b) { return a.offset < b.offset; });
        for (size_t i = 1; i < relocs.size(); i++)
            if (relocs[i].offset < relocs[i-1].offset + relocs[i-1].Width()) Fail("overlapping relocations");
    }

    void Place() {
        uint64_t cursor = 0;
        auto advance = [&](Piece &p) {
            auto align = std::max(p.alignment, p.place.alignment);
            auto residue = (uint64_t)std::max<int64_t>(0, p.place.residue);
            auto step = p.place.residue < 0 ? align : std::max(align, group.cacheline);
            if (residue % align) Fail("entry residue conflicts with native or requested alignment: " + p.name);
            auto next = [&](uint64_t n) { return n <= residue ? residue : Align(n - residue, step) + residue; };
            uint64_t start = p.place.offset < 0 ? next(cursor) : (uint64_t)p.place.offset;
            if (start < cursor || next(start) != start) Fail("fixed offset conflicts with ordering or alignment: " + p.name);
            for (auto [first, end] : group.slots) {
                if (start >= end || p.size <= first - std::min(start, first)) continue;
                if (p.place.offset >= 0) Fail("fixed offset overlaps a reserved slot: " + p.name);
                start = next(end);
            }
            if (start >= INT32_MAX || p.size >= INT32_MAX - start) Fail("image exceeds 32-bit placement range");
            p.offset = start;
            cursor = start + p.size;
            payload += p.size;
        };
        size_t i = 0;
        for (int perm = 0; perm < 3; perm++) {
            uint64_t start = cursor;
            while (i < pieces.size() && pieces[i].perm == perm) advance(pieces[i++]);
            if (mapped && perm == 0) for (auto &[name, offset] : imports) {
                Piece stub {name, 0, 0, 16, 8, 0, {}, {}};
                advance(stub);
                offset = stub.offset;
            }
            if (i == pieces.size() && cursor > start && !group.slots.empty())
                cursor = std::max(cursor, group.slots.back().second);
            if (cursor == start) continue;
            image_size = cursor;
            auto end = Align(cursor, group.page);
            if (end >= INT32_MAX) Fail("page-rounded image exceeds 32-bit placement range");
            rounding += end - cursor;
            ranges.push_back({perm, start, end - start});
            cursor = end;
        }
        mapped_size = cursor;
        padding = mapped_size - payload - rounding;
        if (padding + rounding > group.budget)
            Fail(cat("padding budget exceeded: ", padding + rounding, " bytes, budget ", group.budget));
    }

    void Script(string &script) const {
        auto path = AbsolutePath(object);
        if (path.find_first_of("\"\\\n\r") != string::npos) Fail("unsupported object path for linker script");
        for (auto &range : ranges) {
            Append(script, "  ", Output(range.perm), " ALIGN(", group.page, ") : {\n");
            if (range.offset == 0) Append(script, "    HIDDEN(", group.symbol, "_base = .);\n");
            for (auto &p : pieces) if (p.perm == range.perm) {
                Append(script, "    . = ", p.offset - range.offset, "; KEEP(\"", path, "\"(", p.name, "))\n");
            }
            Append(script, "    . = ", range.size, ";\n  }\n");
        }
    }

    string Normalized(const Piece &p, string_view bytes) const {
        string result(bytes);
        auto it = lower_bound(relocs.begin(), relocs.end(), p.offset,
                              [](auto &r, uint64_t off) { return r.offset < off; });
        for (; it != relocs.end() && it->offset < p.offset + p.size; ++it)
            std::fill_n(result.begin() + (it->offset - p.offset), it->Width(), '\0');
        return result;
    }

    uint64_t Verify(const LocalityElf &elf) const {
        auto &h = elf.header;
        if (h.e_type != ET_DYN && h.e_type != ET_EXEC) Fail("expected a linked ELF executable");
        auto segments = elf.Table<Elf64_Phdr>(h.e_phoff, h.e_phnum * sizeof(Elf64_Phdr), h.e_phentsize);
        uint64_t base = 0;
        bool gotbase = false;
        map<int, const Elf64_Shdr *> outputs;
        for (auto &r : ranges) {
            auto name = Output(r.perm);
            const Elf64_Shdr *out = nullptr;
            for (size_t i = 1; i < elf.sections.size(); i++)
                if (elf.Name(i) == name) out = &elf.sections[i];
            if (!out || out->sh_size != r.size || out->sh_addr % group.page || out->sh_addr < r.offset)
                Fail("linker did not preserve dedicated section limits: " + name);
            if (!gotbase) { base = out->sh_addr - r.offset; gotbase = true; }
            if (out->sh_addr != base + r.offset) Fail("linker changed group-relative layout: " + name);
            outputs[r.perm] = out;
            unsigned flags = PF_R | (r.perm == 0 ? PF_X : r.perm == 2 ? PF_W : 0);
            bool covered = false;
            for (auto &p : segments) {
                if (r.perm == 2 && p.p_type == PT_GNU_RELRO &&
                    (p.p_vaddr & ~(group.page - 1)) < out->sh_addr + r.size &&
                    ((p.p_vaddr + p.p_memsz) & ~(group.page - 1)) > out->sh_addr)
                    Fail("linker made required writable data read-only");
                if (p.p_type != PT_LOAD || !p.p_memsz) continue;
                uint64_t lo = p.p_vaddr & ~(group.page - 1), hi = Align(p.p_vaddr + p.p_memsz, group.page);
                if (lo >= out->sh_addr + r.size || hi <= out->sh_addr) continue;
                if ((p.p_flags & (PF_R | PF_W | PF_X)) != flags) Fail("incorrect final page permissions: " + name);
                covered |= lo <= out->sh_addr && hi >= out->sh_addr + r.size;
            }
            if (!covered) Fail("linker omitted a required load segment: " + name);
        }
        map<string_view, const Elf64_Sym *> syms;
        for (auto &s : elf.symbols) if (s.st_shndx != SHN_UNDEF) syms[elf.Name(s)] = &s;
        for (auto &m : members) {
            auto it = syms.find(m.native);
            if (it == syms.end() || it->second->st_value != base + m.offset || it->second->st_size != m.size)
                Fail("linker changed member offset or size: " + m.name);
        }
        for (auto &p : pieces) {
            auto s = outputs.at(p.perm);
            auto offset = base + p.offset - s->sh_addr;
            if (offset > s->sh_size || p.size > s->sh_size - offset) Fail("invalid linked section extent");
            if (s->sh_type == SHT_NOBITS && p.bytes.empty()) continue;
            auto linked = elf.Slice(s->sh_offset + offset, p.size);
            if (p.bytes.empty() ? linked.find_first_not_of('\0') != string_view::npos :
                Normalized(p, linked) != Normalized(p, p.bytes)) Fail("linker changed native bytes: " + p.name);
        }
        return base;
    }

    string Manifest(const vector<string> &flags, const string &cc, const string &goose,
                    optional<uint64_t> address = {}) {
        vector<string> ms, rs, ss, imports_json, input, slots;
        for (auto &m : members) {
            auto number = [&](uint64_t n) { return cat(n); };
            ms.push_back(BenchObject({{"name",BenchString(m.name)}, {"signature",BenchString(m.signature)},
                {"symbol",BenchString(m.native)}, {"kind",BenchString(m.function ? "function" : "data")},
                {"size",number(m.size)}, {"offset",number(m.offset)}, {"page",number(m.offset / group.page)},
                {"entry_residue",m.function ? number(m.offset % group.cacheline) : "null"},
                {"data_offset",m.function ? "null" : number(m.offset)}, {"permissions",BenchString(Perm(m.perm))}}));
        }
        for (auto &r : relocs) rs.push_back(BenchObject({{"offset",cat(r.offset)}, {"type",BenchString(RelocName(r.type))},
            {"width",cat(r.Width())}, {"addend",cat(r.addend)}, {"symbol",BenchString(r.symbol)},
            {"external",r.external ? "true" : "false"},
            {"target_offset",r.external && !mapped ? "null" : cat(r.target)}}));
        for (auto &[name, offset] : imports) imports_json.push_back(BenchObject({{"symbol",BenchString(name)},
            {"stub_offset",mapped ? cat(offset) : "null"}}));
        for (auto &r : ranges) ss.push_back(BenchObject({{"offset",cat(r.offset)}, {"size",cat(r.size)},
            {"permissions",BenchString(Perm(r.perm))}}));
        for (auto [first, end] : group.slots) slots.push_back(BenchObject({{"offset",cat(first)}, {"size",cat(end-first)}}));
        for (auto &p : pieces) input.push_back(BenchObject({{"name",BenchString(p.name)}, {"offset",cat(p.offset)},
            {"alignment",cat(p.alignment)}, {"size",cat(p.size)},
            {"sha256",BenchString(BenchHash(Normalized(p, p.bytes)))}}));
        BenchFields fields {{"name",BenchString(group.name)}, {"architecture",BenchString("x86_64")},
            {"abi",BenchString("linux-elf-sysv")}, {"compiler",BenchString(cc)}, {"goose",BenchString(goose)},
            {"flags",BenchStrings(flags)}, {"page_size",cat(group.page)}, {"cache_line_size",cat(group.cacheline)},
            {"payload_bytes",cat(payload)}, {"padding_bytes",cat(padding)}, {"page_rounding_bytes",cat(rounding)},
            {"relocation_metadata_bytes",cat(mapped ? relocs.size() * 32 + imports.size() * 16 : 0)},
            {"padding_budget",cat(group.budget)}, {"image_size",cat(image_size)}, {"mapped_size",cat(mapped_size)},
            {"mode",BenchString(mapped ? "mapped" : "static")}, {"members",BenchArray(ms)},
            {"sections",BenchArray(ss)}, {"input_sections",BenchArray(input)}, {"relocations",BenchArray(rs)},
            {"imports",BenchArray(imports_json)}, {"declared_imports",BenchStrings(vector<string>(group.imports.begin(), group.imports.end()))},
            {"reserved_slots",BenchArray(slots)}};
        identity = BenchHash(BenchObject(fields));
        fields.emplace_back("image_identity", BenchString(identity));
        fields.emplace_back("link_address",address ? cat(*address) : "null");
        return BenchObject(fields);
    }

    void Descriptor(string &out, const string &manifest) const {
        auto &prefix = group.symbol;
        auto str = [](string_view s) { return CodeGen::CStr(s); };
        auto array = [&](const string &type, const string &name, const vector<string> &items) {
            if (items.empty()) return string("NULL, 0");
            auto symbol = cat(prefix, "_", name);
            Append(out, "static const ", type, " ", symbol, "[] = {\n");
            for (auto &item : items) Append(out, "    ", item, ",\n");
            Append(out, "};\n");
            return cat(symbol, ", ", items.size());
        };
        vector<string> chunks, range_entries, relocation_entries, stubs, symbol_entries;
        map<string, string> aliases;
        if (mapped) {
            for (auto &[name, offset] : imports) {
                auto alias = cat(prefix, "_import_", LocalityProgram::Encode(name));
                Append(out, "extern const uint8_t ", alias, "[] __asm__(", str(name), ");\n");
                aliases.emplace(name, alias);
                stubs.push_back(cat("{", offset, ", ", alias, "}"));
            }
            for (auto &p : pieces) if (!p.bytes.empty()) {
                auto data = cat(prefix, "_bytes_", chunks.size());
                Append(out, "static const uint8_t ", data, "[] = ", str(p.bytes), ";\n");
                chunks.push_back(cat("{", p.offset, ", ", p.size, ", ", data, "}"));
            }
            for (auto &r : ranges)
                range_entries.push_back(cat("{", r.offset, ", ", r.size, ", ",
                    r.perm == 0 ? "GS_PAGE_EXEC" : r.perm == 1 ? "GS_PAGE_READ" : "GS_PAGE_WRITE", "}"));
            for (auto &r : relocs) {
                bool absolute = r.type == R_X86_64_64;
                auto native = absolute && r.external ? aliases.at(r.symbol) : "NULL";
                relocation_entries.push_back(cat("{", r.offset, ", ", r.target, ", ",
                    r.addend == INT64_MIN ? "INT64_MIN" : cat(r.addend, "LL"), ", ",
                    absolute ? "1" : "0", ", ", native, "}"));
            }
        }
        for (auto &m : members)
            symbol_entries.push_back(cat("{", str(m.name), ", ", str(m.signature), ", ", str(m.native),
                ", ", m.offset, ", ", m.size, ", ", m.function ? "1" : "0", "}"));
        auto c = array("gs_locality_chunk", "chunks", chunks);
        auto r = array("gs_locality_range", "ranges", range_entries);
        auto x = array("gs_locality_relocation", "relocs", relocation_entries);
        auto t = array("gs_locality_stub", "stubs", stubs);
        auto s = array("gs_locality_symbol", "symbols", symbol_entries);
        if (!mapped) Append(out, "extern const uint8_t ", prefix, "_base[];\n");
        Append(out, "static const gs_locality_image ", prefix, "_image = {\n  ",
            str(group.name), ", ", str(manifest), ", ", group.page, ", ", mapped_size, ", ",
            mapped ? "NULL" : cat(prefix, "_base"), ",\n  ", c, ", ", r, ", ", x, ", ", t, ", ", s, "\n};\n");
        if (mapped) Append(out, "static gs_shared_cap ", prefix, "_owner;\n",
            "void *gs_locality_default_", prefix, "(const char *name) {\n"
            "    return gs_locality_default_address(&", prefix, "_image, &", prefix, "_owner, name);\n}\n");
    }
};

inline int BuildLocalityExecutable(LocalityProgram &program, const Builder &builder,
        const string &root, const string &source, const string &dir, const string &output,
        const vector<string> &responses, bool mapped, vector<string> configuration,
        const string &compiler, const string &runtimeheader) {
    auto page = sysconf(_SC_PAGESIZE);
    if (builder.tc.name != "gcc" && builder.tc.name != "clang")
        throw CompileError {"locality requires GCC or Clang on Linux x86-64"};
    vector<string> flags {"-fPIC", "-ffunction-sections", "-fdata-sections", "-fno-lto", "-g0",
        "-fno-unwind-tables", "-fno-asynchronous-unwind-tables", "-falign-functions=1"};
    if (builder.tc.name == "gcc") {
        flags.push_back("-fno-ipa-icf");
        flags.push_back("-fno-merge-constants");
        flags.push_back("-fno-reorder-blocks-and-partition");
    }
    auto nativeflags = builder.CFlags();
    configuration.insert(configuration.end(), nativeflags.begin(), nativeflags.end());
    configuration.insert(configuration.end(), flags.begin(), flags.end());
    auto native_identity = cat(builder.tc.name, " ", builder.tc.version);
    vector<LocalityImage> images;
    vector<string> objects;
    string descriptors = runtimeheader, script = "SECTIONS {\n";
    for (auto &[name, group] : program.groups) {
        if (page <= 0 || (uint64_t)page != group.page)
            program.Fail(group.line, "declared protection page size differs from the build target");
        auto base = cat(dir, "/locality-", BenchHash(name).substr(0, 16));
        auto cfile = base + ".c", raw = base + ".raw.o", object = base + ".o";
        if (!WriteFileMakingDirs(cfile, group.c))
            throw CompileError {cat("cannot write locality C: ", cfile)};
        if (!builder.CompileObject(cfile, raw, cat("compiling locality group ", name), base + ".log", flags))
            return 1;
        // At native O0 the C compiler can emit every static runtime helper.
        // Retain only sections reachable from declared members, including
        // edges the native compiler introduced, before inspecting the image.
        vector<string> prune {builder.tc.cc, "-fuse-ld=bfd", "-nostdlib", "-no-pie", "-r",
            "-Wl,--gc-sections,--no-relax", raw, "-o", object};
        for (auto &[symbol, _] : group.members) prune.push_back("-Wl,-u," + symbol);
        if (!builder.Run(prune, cat("collecting locality sections for ", name), base + ".collect.log"))
            return 1;
        auto &image = images.emplace_back(group, object, mapped);
        image.Descriptor(descriptors, image.Manifest(configuration, native_identity, compiler));
        if (!mapped) {
            image.Script(script);
            objects.push_back(object);
        }
    }
    Append(descriptors, "const gs_locality_image *gs_locality_find(const uint8_t *name, int64_t len) {\n");
    for (auto &[_, g] : program.groups) {
        Append(descriptors, "    if (len == ", g.name.size(), " && !memcmp(name, ",
            CodeGen::CStr(g.name), ", ", g.name.size(), ")) return &", g.symbol, "_image;\n");
    }
    Append(descriptors, "    return NULL;\n}\n");
    auto desc = cat(dir, "/locality-descriptors");
    if (!WriteFileMakingDirs(desc + ".c", descriptors))
        throw CompileError {"cannot write locality image descriptors"};
    if (!builder.CompileObject(desc + ".c", desc + ".o", "compiling locality image descriptors",
                               desc + ".log", {"-fno-lto"})) return 1;
    objects.push_back(desc + ".o");
    auto runtime = RuntimeObject(builder);
    if (runtime.empty()) return 1;
    objects.push_back(runtime);
    auto exe = builder.opts.exe;
    if (exe.empty()) exe = cat(DirOf(root), output.empty() ? PathStem(root) : output);
    // Verify before publishing. Both paths are under the existing program
    // build lock and the final rename uses a file beside the destination.
    auto staged = cat(dir, "/locality-linked");
    vector<string> linkflags {"-fuse-ld=bfd", "-Wl,--no-relax", "-Wl,-z,separate-code",
        cat("-Wl,-z,max-page-size=", page), "-Wl,-z,text"};
    if (!mapped) {
        auto place = cat(dir, "/locality.ld");
        Append(script, "} INSERT AFTER .text;\n");
        if (!WriteFileMakingDirs(place, script)) throw CompileError {"cannot write locality linker script"};
        linkflags.push_back("-Xlinker");
        linkflags.push_back("-T");
        linkflags.push_back("-Xlinker");
        linkflags.push_back(place);
    }
    if (!builder.Link(source, objects, responses, staged, dir, cat(dir, "/cc.log"), linkflags)) return 1;
    vector<string> manifests;
    optional<LocalityElf> linked;
    if (!mapped) linked.emplace(staged);
    for (auto &image : images) {
        optional<uint64_t> address;
        if (linked) address = image.Verify(*linked);
        manifests.push_back(image.Manifest(configuration, native_identity, compiler, address));
    }
    auto manifest = BenchObject({{"format", "1"}, {"groups", BenchArray(manifests)}}) + "\n";
    std::error_code error;
    auto destination = filesystem::path(exe);
    if (destination.has_parent_path()) filesystem::create_directories(destination.parent_path(), error);
    if (error) throw CompileError {cat("cannot create executable directory: ", error.message())};
    auto temporary = cat(exe, ".locality-", getpid(), ".tmp");
    filesystem::copy_file(staged, temporary, filesystem::copy_options::overwrite_existing, error);
    if (error) throw CompileError {cat("cannot stage verified locality executable: ", error.message())};
    if (!WriteFileMakingDirs(temporary + ".json", manifest)) {
        filesystem::remove(temporary, error);
        throw CompileError {"cannot stage locality placement manifest"};
    }
    error = RenamePath(temporary, exe);
    if (!error) error = RenamePath(temporary + ".json", exe + ".locality.json");
    if (error) throw CompileError {cat("cannot publish locality output: ", error.message())};
    fprintf(builder.msgs, "built %s\nwrote %s.locality.json\n", exe.c_str(), exe.c_str());
    return 0;
}

}  // namespace goose
#endif
