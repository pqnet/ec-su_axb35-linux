#
# spec file for package akmod-ec-su-axb35
#
# Kernel module for the embedded controller of the Sixunited AXB35-02 board
# (GMKtec EVO-X2, Bosgame M5, FEVM FA-EX9, Peladn YO1, NIMO AI MiniPC,
# Corsair AI Workstation 300): fan control, power modes and CPU temperature
# via /sys/class/ec_su_axb35.
#
# Dual-mode spec, following the Fedora akmods conventions:
#
#  * Normal build (rpmbuild -bs / -bb): builds the akmod-ec-su-axb35 package,
#    which embeds this SRPM under /usr/src/akmods/ (as ec-su-axb35-kmod.latest)
#    so akmods can rebuild it per-kernel, plus a kmod-ec-su-axb35 metapackage.
#
#  * akmods rebuild (rpmbuild --rebuild --define "kernels <kver>"): builds
#    kmod-ec-su-axb35-<kver> containing the module for that kernel only.
#    Modules are signed and xz-compressed automatically by the kmodtool rpm
#    macros (brp-kmodsign signs with the local akmods keypair, whose public
#    cert is expected to be enrolled in the firmware MOK).
#
# Build the packages:
#    spectool -g -R akmod-ec-su-axb35.spec        # fetch Source0
#    rpmbuild -bs akmod-ec-su-axb35.spec          # SRPM
#    rpmbuild -bb akmod-ec-su-axb35.spec          # akmod + metapackage
#    sudo dnf install ~/rpmbuild/RPMS/noarch/akmod-ec-su-axb35-*.noarch.rpm
#
# Update the source snapshot: bump the commit global, then Version/Release if
# needed; akmods rebuilds automatically once the new akmod package is
# installed (its posttrans triggers /usr/sbin/akmods).
#
%global kmodname   ec-su-axb35
%global repo       ec-su_axb35-linux
%global commit     f62c2c228959a08683273a26ef3afd8991e69f6d
%global shortcommit %(c=%{commit}; echo ${c:0:7})

%global kmod_pkg_name    kmod-%{kmodname}
%global pkg_kmod_name    %{kmodname}-kmod
%global kmodinstdir_prefix  /lib/modules/
%global kmodinstdir_postfix /extra/%{kmodname}/
%global debug_package %{nil}

Version:   0.1
Release:   1%{?dist}
License:   MIT
URL:       https://github.com/cmetz/%{repo}
Source0:   %{URL}/archive/%{commit}/%{repo}-%{shortcommit}.tar.gz

%if "%{?kernels}" != ""
# ---------------------------------------------------------------------------
# akmods rebuild mode: one kmod package for the kernel given via
# --define "kernels <kver>" (passed by akmodsbuild).
# ---------------------------------------------------------------------------
%global kmod_for_kernel %{kernels}
Name:          %{kmod_pkg_name}-%{kmod_for_kernel}
Summary:       EC driver for Sixunited AXB35-02 boards, built for %{kmod_for_kernel}

# The module needs the ec_read/ec_write symbols exported by the kernel and
# nothing beyond it; kernel-devel provides the build tree.
BuildRequires: kernel-devel
BuildRequires: gcc
BuildRequires: make
Requires:      kernel-uname-r = %{kmod_for_kernel}

%description
Fan control (auto/fixed/curve), power mode and temperature readout for the
embedded controller of the Sixunited AXB35-02 board, built for kernel
%{kmod_for_kernel}.

%global __kmodtool_kernel_uname_r %{kmod_for_kernel}
# Sign (brp-kmodsign + akmods keypair) and xz-compress the module after
# install, per /usr/lib/rpm/macros.d/macros.kmodtool.
%global __spec_install_post \
  %{?__debug_package:%{__debug_install_post}}\
  %{__arch_install_post}\
  %{__os_install_post}\
  %{?__kmodtool_signmodules:%{__kmodtool_modsign_install_post}}\
  %{?__kmodtool_zipmodules:%{__kmodtool_modzip_install_post}}\
  %{nil}

%prep
%autosetup -n %{repo}-%{commit}

%build
make KERNEL_BUILD=%{_usrsrc}/kernels/%{kmod_for_kernel} modules

%install
install -d %{buildroot}%{kmodinstdir_prefix}%{kmod_for_kernel}%{kmodinstdir_postfix}
install -p -m 644 ec_su_axb35.ko \
    %{buildroot}%{kmodinstdir_prefix}%{kmod_for_kernel}%{kmodinstdir_postfix}

%files
%defattr(644,root,root,755)
%dir %{kmodinstdir_prefix}%{kmod_for_kernel}/extra
%{kmodinstdir_prefix}%{kmod_for_kernel}%{kmodinstdir_postfix}

%post
[ -f /boot/System.map-%{kmod_for_kernel} ] && \
    /usr/sbin/depmod -aeF /boot/System.map-%{kmod_for_kernel} %{kmod_for_kernel} || \
    /usr/sbin/depmod -a %{kmod_for_kernel} || :

%postun
[ -f /boot/System.map-%{kmod_for_kernel} ] && \
    /usr/sbin/depmod -aeF /boot/System.map-%{kmod_for_kernel} %{kmod_for_kernel} || \
    /usr/sbin/depmod -a %{kmod_for_kernel} || :

%else
# ---------------------------------------------------------------------------
# Normal mode: the akmod package (embeds this SRPM for akmods) + metapackage.
# ---------------------------------------------------------------------------
Name:          akmod-%{kmodname}
Summary:       Akmod package for the %{kmodname} kernel module(s)
BuildArch:     noarch

Requires:      kmodtool
Requires:      akmods
Requires:      %{kmod_pkg_name} >= %{?epoch:%{epoch}:}%{version}
Provides:      %{kmod_pkg_name} = %{?epoch:%{epoch}:}%{version}-%{release}

%description
This package provides the akmod package for the %{kmodname} kernel module(s):
fan control, power modes and temperature readout for the embedded controller
of the Sixunited AXB35-02 board. akmods rebuilds the module for every
installed kernel; the public signing key is the local akmods keypair
(/etc/pki/akmods), whose certificate must be enrolled in the firmware MOK
when Secure Boot is enabled.

# Re-package this spec as an SRPM into the akmods source directory at build
# time; akmods then rebuilds it per-kernel from /usr/src/akmods/.
%global akmod_install mkdir -p %{buildroot}%{_usrsrc}/akmods/ ; rpmbuild --define "_sourcedir %{_sourcedir}" --define "_srcrpmdir %{buildroot}%{_usrsrc}/akmods/" -bs --nodeps %{_specdir}/%{name}.spec ; ln -s $(ls %{buildroot}%{_usrsrc}/akmods/) %{buildroot}%{_usrsrc}/akmods/%{pkg_kmod_name}.latest

%install
%{akmod_install}

%posttrans
nohup /usr/sbin/akmods --from-akmod-posttrans --akmod %{kmodname} &> /dev/null &

%post
[ -x /usr/sbin/akmods-ostree-post ] && \
    /usr/sbin/akmods-ostree-post %{kmodname} %{_usrsrc}/akmods/%{pkg_kmod_name}-%{version}-%{release}.src.rpm || :

%files
%defattr(-,root,root,-)
%{_usrsrc}/akmods/*

%package -n %{kmod_pkg_name}
Summary:       Metapackage which tracks the %{kmodname} kernel module for the newest kernel
Provides:      %{kmod_pkg_name} = %{?epoch:%{epoch}:}%{version}-%{release}
Requires:      akmod-%{kmodname} = %{?epoch:%{epoch}:}%{version}-%{release}

%description -n %{kmod_pkg_name}
This is a meta-package without payload whose sole purpose is to require the
%{kmodname} kernel module(s) for the newest kernel, to make sure you get it
together with a new kernel.

%files -n %{kmod_pkg_name}
%defattr(644,root,root,755)
%endif

%changelog
* Tue Dec 15 2026 Pascal Quirk <pq@localhost> - 0.1-1
- Initial packaging of the ec-su_axb35 EC driver as an akmod
