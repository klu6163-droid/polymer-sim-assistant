"""polymer-sim-assistant Streamlit app for local offline workflows."""

from __future__ import annotations

import hashlib
from pathlib import Path

import streamlit as st

from psa.app.detector import (
    FileDetectionResult,
    FileStatus,
    FileType,
    detect_file_type,
    detect_folder,
    get_status_color,
)
from psa.ui.helpers import ensure_output_dirs, save_uploaded_file

FILE_TYPE_LABELS = {
    FileType.GAUSSIAN_INPUT: "Gaussian 输入文件",
    FileType.GAUSSIAN_OUTPUT: "Gaussian 输出文件",
    FileType.LAMMPS_INPUT: "LAMMPS 输入脚本",
    FileType.LAMMPS_LOG: "LAMMPS 日志",
    FileType.GROMACS_MDP: "GROMACS MDP 参数文件",
    FileType.HPC_SCRIPT: "HPC 提交脚本",
    FileType.UNKNOWN: "未知类型",
}

STATUS_LABELS = {
    FileStatus.COMPLETED: "已完成",
    FileStatus.FAILED: "失败",
    FileStatus.RUNNING: "运行中",
    FileStatus.UNKNOWN: "未知",
}

SUMMARY_LABELS = {
    "route": "计算路线",
    "charge": "电荷",
    "multiplicity": "自旋多重度",
    "scf_energy": "SCF 能量",
    "zpe": "零点能校正",
    "gibbs_energy": "Gibbs 自由能",
    "simulation_type": "模拟类型",
    "stage": "阶段",
    "dt": "时间步长/步长",
    "nsteps": "步数",
    "scheduler": "调度系统",
    "software": "软件",
    "nproc": "核心/任务数",
    "memory": "内存",
}

VALUE_LABELS = {
    "tensile test": "拉伸测试",
    "minimization": "能量最小化",
    "NPT equilibration": "NPT 平衡",
    "NVT equilibration": "NVT 平衡",
    "energy minimization": "能量最小化",
    "production MD": "生产 MD",
}

ISSUE_LABELS = {
    "No %mem specification": "未设置 %mem 内存参数",
    "No %nproc specification": "未设置 %nproc 核心数参数",
    "Error detected in output": "输出文件中检测到错误",
    "Lost atoms detected": "检测到 lost atoms",
    "Bond/angle/dihedral atoms missing": "检测到键/角/二面角相关原子缺失",
    "lost_atoms": "检测到 lost atoms",
    "bond_atoms_missing": "检测到键/角/二面角相关原子缺失",
    "out_of_range": "检测到 out of range",
    "numerical_instability": "检测到数值不稳定",
    "segmentation_fault": "检测到 segmentation fault",
    "temperature_anomaly": "温度异常偏高",
    "pressure_anomaly": "压力异常偏高",
}

ACTION_LABELS = {
    "Check input file with Gaussian checker": "使用 Gaussian checker 检查输入文件",
    "Parse full output for detailed results": "解析完整输出，查看详细结果",
    "Generate restart file if needed": "需要时生成 restart 文件",
    "Check error details and fix input": "检查错误信息并修正输入文件",
    "Parse log for thermodynamic data": "解析日志中的热力学数据",
    "Check for simulation issues": "检查模拟异常",
    "Verify input parameters": "核对输入参数",
    "Verify MDP parameters for your system": "核对当前体系的 MDP 参数",
    "Verify resource requirements": "核对资源申请参数",
}


def _widget_key(prefix: str, filepath: Path) -> str:
    """Return a stable Streamlit key that does not collide on duplicate names."""
    digest = hashlib.sha1(str(filepath).encode("utf-8", errors="replace")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def _value_label(value: object) -> object:
    """Translate known summary values for display."""
    if isinstance(value, str):
        return VALUE_LABELS.get(value, value)
    return value


def _issue_label(issue: str) -> str:
    """Translate known detector/parser issue messages."""
    return ISSUE_LABELS.get(issue, issue)


def _action_label(action: str) -> str:
    """Translate known recommended actions."""
    return ACTION_LABELS.get(action, action)


def _run_gaussian_checker(filepath: Path) -> None:
    """Run Gaussian input checker."""
    from psa.gaussian.checker import check_input_file

    with st.spinner(f"正在检查 {filepath.name}..."):
        issues = check_input_file(str(filepath))

    if not issues:
        st.success("输入文件通过基础检查。")
        return

    st.error(f"发现 {len(issues)} 个问题：")
    for i, issue in enumerate(issues, 1):
        st.write(f"{i}. {_issue_label(issue)}")


def _run_gaussian_parser(filepath: Path) -> None:
    """Run Gaussian output parser."""
    from psa.gaussian.output_parser import parse_log

    with st.spinner(f"正在解析 {filepath.name}..."):
        data = parse_log(str(filepath), verbose=False)

    st.subheader("解析结果")
    col1, col2, col3 = st.columns(3)
    with col1:
        if data.normal_termination:
            st.success("正常结束")
        else:
            st.error("异常结束")
    with col2:
        if data.scf_energies:
            st.metric("SCF Energy (Hartree)", f"{data.scf_energies[-1]:.8f}")
        else:
            st.metric("SCF Energy", "N/A")
    with col3:
        if data.e_gibbs is not None:
            st.metric("Gibbs Free Energy", f"{data.e_gibbs:.8f}")
        else:
            st.metric("Gibbs Free Energy", "N/A")

    if data.frequencies:
        n_imag = sum(1 for f in data.frequencies if f < 0)
        st.write(f"**频率：** {len(data.frequencies)} 个模式，其中 {n_imag} 个虚频")
        if n_imag > 0:
            st.warning(f"发现 {n_imag} 个虚频")


def _run_gaussian_restart(filepath: Path) -> None:
    """Generate Gaussian standalone restart file."""
    from psa.gaussian.restart import make_standalone_from_log

    with st.spinner("正在生成 restart 文件..."):
        out_dir = ensure_output_dirs()
        out_path = str(out_dir / f"restart_{filepath.stem}.gjf")
        result = make_standalone_from_log(str(filepath), out=out_path)

    if not result:
        st.error("restart 文件生成失败")
        return

    st.success(f"已生成：{Path(result).name}")
    content = Path(result).read_text(encoding="utf-8")
    st.code(content, language=None)
    st.download_button(
        label="下载 Restart 文件",
        data=content,
        file_name=Path(result).name,
        mime="text/plain",
    )


def _run_lammps_parser(filepath: Path) -> None:
    """Run LAMMPS log parser."""
    from psa.lammps.output_parser import parse_log

    with st.spinner(f"正在解析 {filepath.name}..."):
        result = parse_log(str(filepath), verbose=False)

    st.subheader("解析结果")
    if result.get("normal_termination"):
        st.success("正常结束")
    else:
        st.error("异常结束或状态未知")

    if result.get("issues"):
        st.warning("检测到问题：")
        for issue in result["issues"]:
            st.write(f"- {_issue_label(issue)}")

    if result.get("thermo_data"):
        st.write(f"**热力学数据点：** {len(result['thermo_data'])}")
        temps = [d["temp"] for d in result["thermo_data"] if "temp" in d]
        if temps:
            st.metric("平均温度 (K)", f"{sum(temps) / len(temps):.2f}")


def _show_mdp_details(filepath: Path) -> None:
    """Show GROMACS MDP file details."""
    content = filepath.read_text(encoding="utf-8", errors="replace")
    st.subheader("MDP 文件内容")
    st.code(content, language=None)

    st.subheader("关键参数")
    for line in content.splitlines()[:30]:
        stripped = line.strip()
        if stripped and not stripped.startswith(";"):
            st.text(stripped)


def _show_hpc_details(filepath: Path) -> None:
    """Show HPC script details."""
    content = filepath.read_text(encoding="utf-8", errors="replace")
    st.subheader("脚本内容")
    st.code(content, language="bash")

    if "#SBATCH" in content:
        st.info("调度系统：SLURM")
    elif "#PBS" in content:
        st.info("调度系统：PBS")


def _render_action_buttons(result: FileDetectionResult) -> None:
    """Render action buttons based on file type."""
    if result.file_type == FileType.GAUSSIAN_INPUT:
        st.divider()
        if st.button(f"检查输入：{result.filepath.name}", key=_widget_key("check", result.filepath)):
            _run_gaussian_checker(result.filepath)
    elif result.file_type == FileType.GAUSSIAN_OUTPUT:
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            if st.button(f"解析输出：{result.filepath.name}", key=_widget_key("parse", result.filepath)):
                _run_gaussian_parser(result.filepath)
        with col2:
            if st.button(f"生成 Restart：{result.filepath.name}", key=_widget_key("restart", result.filepath)):
                _run_gaussian_restart(result.filepath)
    elif result.file_type == FileType.LAMMPS_LOG:
        st.divider()
        if st.button(f"解析日志：{result.filepath.name}", key=_widget_key("lammps", result.filepath)):
            _run_lammps_parser(result.filepath)
    elif result.file_type == FileType.GROMACS_MDP:
        st.divider()
        if st.button(f"查看 MDP：{result.filepath.name}", key=_widget_key("mdp", result.filepath)):
            _show_mdp_details(result.filepath)
    elif result.file_type == FileType.HPC_SCRIPT:
        st.divider()
        if st.button(f"查看脚本：{result.filepath.name}", key=_widget_key("hpc", result.filepath)):
            _show_hpc_details(result.filepath)


def _render_file_result(result: FileDetectionResult) -> None:
    """Render a single file detection result."""
    file_type_label = FILE_TYPE_LABELS.get(result.file_type, "未知类型")
    status_label = STATUS_LABELS.get(result.status, "未知")
    status_color = get_status_color(result.status)

    with st.expander(f"文件：{result.filepath.name}", expanded=True):
        col_type, col_status = st.columns([2, 1])
        with col_type:
            st.markdown(f"**类型：** {file_type_label}")
            st.caption(f"路径：`{result.filepath}`")
        with col_status:
            st.markdown(f"**状态：** :{status_color}[{status_label}]")

        if result.summary:
            st.subheader("摘要")
            for key, value in result.summary.items():
                label = SUMMARY_LABELS.get(key, key)
                value = _value_label(value)
                if isinstance(value, float):
                    st.text(f"{label}: {value:.8f}")
                elif isinstance(value, int):
                    st.text(f"{label}: {value:,}")
                else:
                    st.text(f"{label}: {value}")

        if result.issues:
            st.subheader("问题")
            for issue in result.issues:
                st.warning(_issue_label(issue))

        if result.recommended_actions:
            st.subheader("建议操作")
            for action in result.recommended_actions:
                st.text(f"- {_action_label(action)}")

        _render_action_buttons(result)


st.set_page_config(
    page_title="聚合物模拟助手",
    page_icon="PSA",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    .main {
        padding-top: 2rem;
    }
    .stMetric {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 1rem;
        border-left: 4px solid #0066cc;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    h1 {
        color: #1a1a2e;
    }
    h2, h3 {
        color: #16213e;
    }
</style>
""",
    unsafe_allow_html=True,
)

ensure_output_dirs()

st.title("聚合物模拟助手")
st.caption("计算化学与分子动力学工作流辅助工具")
st.divider()

col_upload, col_results = st.columns([1, 2])

with col_upload:
    st.header("导入文件")
    uploaded_files = st.file_uploader(
        "把文件拖到这里",
        type=["gjf", "com", "log", "out", "in", "mdp", "sh", "slurm", "pbs"],
        accept_multiple_files=True,
        help="支持 Gaussian、LAMMPS、GROMACS 和 HPC 脚本",
        key="file_upload",
    )

    st.subheader("或者分析文件夹")
    folder_path = st.text_input(
        "输入文件夹路径",
        placeholder=r"C:\path\to\results or /path/to/results",
        help="输入本地文件夹路径，用于扫描常见计算化学文件",
        key="folder_path",
    )

    analyze_clicked = st.button("开始分析", type="primary", use_container_width=True)

with col_results:
    st.header("分析结果")

    if "results" not in st.session_state:
        st.session_state.results = []

    if uploaded_files and analyze_clicked:
        st.session_state.results = []
        progress = st.progress(0, text="正在分析文件...")

        for i, uploaded in enumerate(uploaded_files):
            saved_path = save_uploaded_file(uploaded)
            result = detect_file_type(saved_path)
            st.session_state.results.append(result)
            progress.progress((i + 1) / len(uploaded_files), text=f"正在分析 {uploaded.name}...")

        progress.empty()

    elif folder_path and analyze_clicked:
        folder = Path(folder_path)
        if not folder.is_dir():
            st.error(f"文件夹不存在：{folder_path}")
        else:
            st.session_state.results = []
            progress = st.progress(0, text="正在扫描文件夹...")
            results = detect_folder(folder)

            if not results:
                st.warning("这个文件夹里没有找到支持的计算化学文件。")

            for i, result in enumerate(results):
                st.session_state.results.append(result)
                progress.progress((i + 1) / len(results), text=f"正在分析 {result.filepath.name}...")

            progress.empty()

    if st.session_state.results:
        total = len(st.session_state.results)
        completed = sum(1 for r in st.session_state.results if r.status == FileStatus.COMPLETED)
        failed = sum(1 for r in st.session_state.results if r.status == FileStatus.FAILED)
        unknown = sum(1 for r in st.session_state.results if r.status == FileStatus.UNKNOWN)

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("文件总数", total)
        with col2:
            st.metric("已完成", completed)
        with col3:
            st.metric("失败", failed, delta_color="inverse" if failed > 0 else "normal")
        with col4:
            st.metric("未知", unknown)

        st.divider()

        for result in st.session_state.results:
            _render_file_result(result)
    else:
        st.info("请上传文件或输入文件夹路径，然后点击“开始分析”。")
