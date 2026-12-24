package io.github.kmh888.andvmhelper;

import android.app.ActivityManager;
import android.content.Context;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import android.os.Build;
import android.text.TextUtils;
import android.util.DisplayMetrics;
import android.view.WindowManager;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

public final class HardwareProfile {
    private HardwareProfile() {}

    public static String cpuAbi() {
        String[] abis = Build.SUPPORTED_ABIS;
        return abis == null || abis.length == 0 ? Build.CPU_ABI : TextUtils.join(", ", Arrays.asList(abis));
    }

    public static String queryGlRenderer() {
        EGLDisplay d = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY);
        if (d == EGL14.EGL_NO_DISPLAY) return "EGL_NO_DISPLAY";
        int[] v = new int[2];
        if (!EGL14.eglInitialize(d, v, 0, v, 1)) return "EGL_INIT_FAILED";
        EGLContext c = EGL14.EGL_NO_CONTEXT;
        EGLSurface s = EGL14.EGL_NO_SURFACE;
        try {
            int[] ca = {EGL14.EGL_SURFACE_TYPE, EGL14.EGL_PBUFFER_BIT, EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_NONE};
            EGLConfig[] cfgs = new EGLConfig[1];
            int[] n = new int[1];
            if (!EGL14.eglChooseConfig(d, ca, 0, cfgs, 0, 1, n, 0) || n[0] == 0) return "NO_EGL_CONFIG";
            int[] xa = {EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE};
            c = EGL14.eglCreateContext(d, cfgs[0], EGL14.EGL_NO_CONTEXT, xa, 0);
            if (c == EGL14.EGL_NO_CONTEXT) return "NO_EGL_CONTEXT";
            int[] sa = {EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE};
            s = EGL14.eglCreatePbufferSurface(d, cfgs[0], sa, 0);
            if (s == EGL14.EGL_NO_SURFACE || !EGL14.eglMakeCurrent(d, s, s, c)) return "EGL_MAKE_CURRENT_FAILED";
            return safe(GLES20.glGetString(GLES20.GL_VENDOR)) + " | "
                    + safe(GLES20.glGetString(GLES20.GL_RENDERER)) + " | "
                    + safe(GLES20.glGetString(GLES20.GL_VERSION));
        } catch (Throwable t) {
            return "GPU_QUERY_ERROR: " + t.getClass().getSimpleName();
        } finally {
            EGL14.eglMakeCurrent(d, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
            if (s != EGL14.EGL_NO_SURFACE) EGL14.eglDestroySurface(d, s);
            if (c != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(d, c);
            EGL14.eglTerminate(d);
        }
    }

    public static long memoryMb(Context ctx) {
        ActivityManager am = (ActivityManager) ctx.getSystemService(Context.ACTIVITY_SERVICE);
        if (am == null) return 0;
        ActivityManager.MemoryInfo i = new ActivityManager.MemoryInfo();
        am.getMemoryInfo(i);
        return i.totalMem / 1048576L;
    }

    public static String screen(Context ctx) {
        WindowManager wm = (WindowManager) ctx.getSystemService(Context.WINDOW_SERVICE);
        DisplayMetrics m = new DisplayMetrics();
        if (wm != null && wm.getDefaultDisplay() != null) wm.getDefaultDisplay().getRealMetrics(m);
        return m.widthPixels + "x" + m.heightPixels + " @ " + Math.round(m.densityDpi) + "dpi";
    }

    public static String classifyGpu(String info) {
        String t = safe(info).toLowerCase(Locale.ROOT);
        if (t.contains("virgl") || t.contains("virtio")) return "VirGL/virtio-gpu";
        if (t.contains("llvmpipe") || t.contains("swiftshader") || t.contains("softpipe")) return "软件渲染";
        if (t.contains("nvidia") || t.contains("geforce") || t.contains("rtx")) return "NVIDIA 客户机报告名";
        if (t.contains("amd") || t.contains("radeon")) return "AMD/Radeon 客户机报告名";
        if (t.contains("intel") || t.contains("iris") || t.contains("uhd")) return "Intel 客户机报告名";
        if (t.contains("adreno")) return "Adreno 虚拟/转译报告名";
        if (t.contains("mali")) return "Mali 虚拟/转译报告名";
        return "未知 GPU";
    }

    public static List<String> recommendations(String gpu) {
        String abi = cpuAbi().toLowerCase(Locale.ROOT);
        String g = safe(gpu).toLowerCase(Locale.ROOT);
        List<String> out = new ArrayList<>();
        if (abi.contains("x86")) {
            out.add("x86_64 镜像优先使用 WHPX/KVM；ARM 应用转译不等同于 ARM 真机性能。");
        } else if (abi.contains("arm64")) {
            out.add("ARM64 客户机在 ARM 主机上更适合原生虚拟化；x86 主机模拟速度较弱。");
        }
        if (g.contains("llvmpipe") || g.contains("swiftshader")) {
            out.add("当前为软件渲染，建议降低分辨率/DPI 并关闭动画和桌面特效。");
        } else if (g.contains("virgl") || g.contains("virtio")) {
            out.add("VirGL/virtio-gpu 异常时，在 Windows 端切回 auto/std 显卡模式。");
        } else {
            out.add("客户机 GPU 名称可能来自虚拟显卡或转译层；保持 auto，只有镜像支持时再尝试 virtio-gl。");
        }
        out.add("无 root/系统签名时不能修改 CPU 调频、GPU 功耗墙或内核调度器。");
        return out;
    }

    public static String summary(Context ctx, String gpu) {
        StringBuilder sb = new StringBuilder();
        sb.append("设备：").append(Build.MANUFACTURER).append(' ').append(Build.MODEL).append('\n');
        sb.append("系统：Android ").append(Build.VERSION.RELEASE).append(" / SDK ").append(Build.VERSION.SDK_INT).append('\n');
        sb.append("CPU ABI：").append(cpuAbi()).append('\n');
        sb.append("内存：").append(memoryMb(ctx)).append(" MB\n");
        sb.append("屏幕：").append(screen(ctx)).append('\n');
        sb.append("GPU：").append(safe(gpu)).append('\n');
        sb.append("分类：").append(classifyGpu(gpu)).append("\n\n建议：\n");
        for (String s : recommendations(gpu)) sb.append("• ").append(s).append('\n');
        return sb.toString();
    }

    private static String safe(String s) { return s == null ? "unknown" : s; }
}
