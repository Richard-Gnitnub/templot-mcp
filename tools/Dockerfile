# Ubuntu 24.04. Only the two worker sources enter the image.
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    build-essential fonts-dejavu-core fonts-liberation python3 python3-pil python3-xlib \
    fonts-wine libxcomposite1 libxcursor1 libxfixes3 libxi6 libxinerama1 libxrandr2 libxrender1 libxxf86vm1 \
    wine64 wine64-tools xvfb xkb-data x11-xkb-utils \
    && useradd --uid 10001 --home-dir /tmp --no-create-home templot
COPY templot_desktop.py /desktop.py
COPY templot_inspect.c /inspect.c
USER 10001
WORKDIR /tmp
ENV HOME=/tmp USER=templot XDG_RUNTIME_DIR=/tmp DISPLAY=:77 \
    PATH=/tmp:/usr/lib/wine:/usr/bin:/bin WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml= \
    WINEBUILD=/usr/lib/wine/winebuild WINELOADER=/usr/lib/wine/wine64 WINESERVER=/usr/lib/wine/wineserver64
ENTRYPOINT ["/usr/bin/python3", "-IB", "/desktop.py"]
