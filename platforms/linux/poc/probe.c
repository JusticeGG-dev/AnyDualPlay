/* SPDX-License-Identifier: Apache-2.0
 * Owned test workload and XTEST input/framebuffer probe. No external assets. */
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <X11/extensions/XTest.h>
#include <poll.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    Display *d = XOpenDisplay(NULL);
    if (!d) return 2;
    Window root = DefaultRootWindow(d);
    const int scale = DisplayWidth(d, DefaultScreen(d)) == 640 &&
                      DisplayHeight(d, DefaultScreen(d)) == 400 ? 2 : 1;
    const int width = 320 * scale, height = 200 * scale;
    if (argc == 3 && (!strcmp(argv[1], "app") || !strcmp(argv[1], "motion"))) {
        const int motion = !strcmp(argv[1], "motion");
        const int app_width = motion ? DisplayWidth(d, DefaultScreen(d)) : width;
        const int app_height = motion ? DisplayHeight(d, DefaultScreen(d)) : height;
        struct pollfd display_fd = {ConnectionNumber(d), POLLIN, 0};
        int prior = -1;
        int count = 0;
        unsigned long color = !strcmp(argv[2], "alpha") ? 0xcc2244 : 0x2255cc;
        Window w = XCreateSimpleWindow(d, root, 0, 0, app_width, app_height, 0, 0, color);
        XStoreName(d, w, argv[2]);
        XSelectInput(d, w, ExposureMask | KeyPressMask);
        XMapWindow(d, w);
        XSetInputFocus(d, w, RevertToParent, CurrentTime);
        GC gc = XCreateGC(d, w, 0, NULL);
        XEvent e;
        for (;;) {
            int redraw = 0;
            if (motion && !XPending(d))
                poll(&display_fd, 1, 16);
            while (!motion || XPending(d)) {
                XNextEvent(d, &e);
                if (e.type == KeyPress) {
                    count++;
                    printf("%s %d\n", argv[2], count);
                    fflush(stdout);
                }
                redraw |= (e.type == Expose || e.type == KeyPress);
                if (!motion) break;
            }
            struct timespec now;
            clock_gettime(CLOCK_MONOTONIC, &now);
            const int tick = (int)((now.tv_sec % 3600) * 30 + now.tv_nsec / 33333334);
            if (redraw || (motion && tick != prior)) {
                prior = tick;
                XSetForeground(d, gc, color);
                XFillRectangle(d, w, gc, 0, 0, app_width, app_height);
                XSetForeground(d, gc, 0xffffff);
                XDrawString(d, w, gc, 20, 40, argv[2], strlen(argv[2]));
                XFillRectangle(d, w, gc, 20, 70, 5 + count * 3, 25);
                if (motion) {
                    const int x = 25 + tick * 13 % (app_width - 190);
                    const int y = 110 + tick * 7 % (app_height - 230);
                    XFillRectangle(d, w, gc, x, y, 150, 100);
                    XSetForeground(d, gc, 0x111828);
                    for (int stripe = 0; stripe < 6; stripe++)
                        XFillRectangle(d, w, gc, x + stripe * 24, y, 8, 100);
                }
                XSync(d, False);
            }
        }
    } else if (argc == 2 && !strcmp(argv[1], "ready")) {
        XSync(d, False);
    } else if (argc == 2 && (!strcmp(argv[1], "key") || !strcmp(argv[1], "key-hold"))) {
        int a, b, c, v;
        if (!XTestQueryExtension(d, &a, &b, &c, &v)) return 3;
        KeyCode key = XKeysymToKeycode(d, XK_space);
        XTestFakeKeyEvent(d, key, True, CurrentTime);
        if (!strcmp(argv[1], "key-hold")) {
            XSync(d, False);
            usleep(120000); /* Let a frame-polled guest observe the button down. */
        }
        XTestFakeKeyEvent(d, key, False, CurrentTime);
        XSync(d, False);
    } else if (argc == 3 && !strcmp(argv[1], "capture")) {
        XImage *im = XGetImage(d, root, 0, 0, width, height, AllPlanes, ZPixmap);
        if (!im) return 4;
        FILE *f = fopen(argv[2], "wb");
        if (!f) return 5;
        fprintf(f, "P6\n%d %d\n255\n", width, height);
        /* CI uses a 24-bit TrueColor Xvfb visual; reject other masks. */
        if (im->red_mask != 0xff0000 || im->green_mask != 0xff00 || im->blue_mask != 0xff) return 6;
        for (int y = 0; y < height; y++) for (int x = 0; x < width; x++) {
            unsigned long p = XGetPixel(im, x, y);
            fputc((p >> 16) & 255, f); fputc((p >> 8) & 255, f); fputc(p & 255, f);
        }
        fclose(f); XDestroyImage(im);
    } else return 1;
    XCloseDisplay(d);
    return 0;
}
