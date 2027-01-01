# Upstream does not version the library, bump on ABI changes:
# https://github.com/ARM-software/astc-encoder/issues/887
%global sover 0.1

# One binary and one library are built per SIMD variant; pick the ones that make
# sense for the architecture. NEON is mandatory on ARMv8, SSE2 is the Fedora
# baseline on both x86 architectures.
%ifarch x86_64
%global isa -DASTCENC_ISA_SSE2=ON -DASTCENC_ISA_SSE41=ON -DASTCENC_ISA_AVX2=ON
%global variants sse2 sse4.1 avx2
%endif
%ifarch %{ix86}
%global isa -DASTCENC_ISA_SSE2=ON
%global variants sse2
%endif
%ifarch aarch64
%global isa -DASTCENC_ISA_NEON=ON
%global variants neon
%endif
%if %{undefined isa}
%global isa -DASTCENC_ISA_NONE=ON
%global variants none
%endif
%ifarch s390x
%global isa -DASTCENC_ISA_NONE=ON -DASTCENC_BIG_ENDIAN=ON
%endif

Name:           astc-encoder
Version:        5.7.1
Release:        3%{?dist}
Summary:        Adaptive Scalable Texture Compression encoder
# The library is Apache-2.0, the command line tools also contain:
# Source/ThirdParty/wuffs-v0.3.c - Apache-2.0
# Source/ThirdParty/tinyexr.h, exr_reader.hh, streamreader.hh - BSD-3-Clause
# stb_image, stb_image_write (header only) - MIT OR Unlicense
License:        Apache-2.0 AND BSD-3-Clause AND (MIT OR Unlicense)
URL:            https://github.com/ARM-software/astc-encoder

Source0:        %{url}/archive/%{version}/%{name}-%{version}.tar.gz
# Upstream sets no SOVERSION, never includes GNUInstallDirs and names each library
# after its SIMD variant. Use a single soname and let glibc-hwcaps pick the best:
Patch0:         %{name}-cmake.patch
# Use the system GoogleTest:
Patch1:         %{name}-gtest.patch

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  gtest-devel
BuildRequires:  stb_image-devel
BuildRequires:  stb_image-static
BuildRequires:  stb_image_write-devel
BuildRequires:  stb_image_write-static

# Newer than the packaged version, which does not have exr_reader.hh:
Provides:       bundled(tinyexr)
Provides:       bundled(wuffs) = 0.3.4

%description
The Arm ASTC Encoder is a command line compressor for the Adaptive Scalable
Texture Compression format, a texture compression format used by the Vulkan and
OpenGL ES graphics APIs. One command line tool is built per SIMD variant, so
that the one matching the host processor can be used.

%package        libs
Summary:        Codec library for %{name}
License:        Apache-2.0

%description    libs
The codec library used by %{name}, for applications that compress or
decompress ASTC textures themselves.

%package        devel
Summary:        Development files for %{name}
License:        Apache-2.0
Requires:       %{name}-libs%{?_isa} = %{version}-%{release}

%description    devel
The %{name}-devel package contains libraries and header files for
developing applications that use %{name}.

%prep
%autosetup -p1

# Use the system stb:
rm Source/ThirdParty/stb_image*.h
sed -i -e 's|"ThirdParty/stb_image|"stb_image|' Source/astcenccli_image_{external,load_store}.cpp

%build
# The CLI veneers are declared without a library type, so %%cmake turning
# BUILD_SHARED_LIBS on makes the tools link against uninstalled libraries. The
# codec library itself is declared SHARED and is unaffected.
# Warnings are errors upstream, which is too brittle for a distribution build.
%cmake \
    -DBUILD_SHARED_LIBS=OFF \
    -DASTCENC_CLI=ON \
    -DASTCENC_SHAREDLIB=ON \
    -DASTCENC_SOVERSION=%{sover} \
    -DASTCENC_UNITTEST=ON \
    -DASTCENC_WERROR=OFF \
    %{isa}
%cmake_build

%install
%cmake_install

install -p -m 0644 -D Source/astcenc.h %{buildroot}%{_includedir}/astcenc/astcenc.h

%check
ctest --test-dir %{_vpath_builddir}/Source --output-on-failure

%files
%license LICENSE.txt
%doc README.md
%{expand:%(for v in %{variants}; do echo "%{_bindir}/astcenc-$v"; done)}

%files libs
%license LICENSE.txt
%{_libdir}/libastcenc.so.%{sover}
%ifarch x86_64
%dir %{_libdir}/glibc-hwcaps
%dir %{_libdir}/glibc-hwcaps/x86-64-v2
%{_libdir}/glibc-hwcaps/x86-64-v2/libastcenc.so.%{sover}
%dir %{_libdir}/glibc-hwcaps/x86-64-v3
%{_libdir}/glibc-hwcaps/x86-64-v3/libastcenc.so.%{sover}
%endif

%files devel
%{_includedir}/astcenc/
%{_libdir}/libastcenc.so

%changelog
* Fri Jan 01 2027 Simone Caronni <negativo17@gmail.com> - 5.7.1-3
- List shared libraries explicitly.
- Reference upstream issue for the missing library version.

* Tue Dec 29 2026 Simone Caronni <negativo17@gmail.com> - 5.7.1-2
- Install all SIMD variants as libastcenc and select them through glibc-hwcaps.
- Move header to the astcenc folder, as expected by FFmpeg.
- Use a downstream library version.
- Use system stb, declare bundled libraries and update license.
- Run unit tests.
- Enable big endian support on s390x.

* Thu Nov 05 2026 Simone Caronni <negativo17@gmail.com> - 5.7.1-1
- Update to 5.7.1.

* Mon Sep 21 2026 Simone Caronni <negativo17@gmail.com> - 5.7.0-1
- First build.
