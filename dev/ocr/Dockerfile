# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
#
# Builds Tesseract for the handheld as one program that needs nothing from the firmware.
# Everything eManuAL doesn't use is left out: other picture formats, the old recognition engine,
# PDF output, networking and threads. Run it with build.sh, which puts the result in emanual/tesseract/.

FROM alpine:3.22 AS build
RUN apk add --no-cache build-base autoconf automake libtool pkgconf linux-headers
ENV CFLAGS="-O3 -mcpu=cortex-a53 -ffunction-sections -fdata-sections" \
    CXXFLAGS="-O3 -mcpu=cortex-a53 -ffunction-sections -fdata-sections" \
    LDFLAGS="-Wl,--gc-sections -s"
WORKDIR /src

ADD --checksum=sha256:c73363397f96eb1295602bf44d708a994ad42046c791bf03ea0505d829bdb6a7 \
    https://github.com/DanBloomberg/leptonica/releases/download/1.87.0/leptonica-1.87.0.tar.gz leptonica.tar.gz
RUN tar -xzf leptonica.tar.gz && cd leptonica-1.87.0 && ./configure --prefix=/usr --disable-shared --disable-programs \
    --without-zlib --without-libpng --without-jpeg --without-giflib --without-libtiff --without-libwebp \
    --without-libwebpmux --without-libopenjpeg && make -j"$(nproc)" && make install

ADD --checksum=sha256:0344a7f4dee60cb59aa3898537db71e704657e7ed5d1ab3d4abf21f15c8a6cdd \
    https://github.com/tesseract-ocr/tesseract/archive/refs/tags/5.5.6.tar.gz tesseract.tar.gz
RUN tar -xzf tesseract.tar.gz && cd tesseract-5.5.6 && ./autogen.sh && ./configure --prefix=/usr --disable-shared \
    --disable-legacy --disable-graphics --disable-openmp --disable-doc --without-archive --without-curl \
    && make -j"$(nproc)" LDFLAGS="$LDFLAGS -all-static" && install -D tesseract /out/tesseract \
    && cp LICENSE /out/LICENSE_TESSERACT.txt && cp ../leptonica-1.87.0/leptonica-license.txt /out/LICENSE_LEPTONICA.txt

ADD --checksum=sha256:a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4 \
    https://musl.libc.org/releases/musl-1.2.5.tar.gz musl.tar.gz
RUN tar -xzOf musl.tar.gz musl-1.2.5/COPYRIGHT > /out/LICENSE_MUSL.txt

FROM scratch
COPY --from=build /out/ /
