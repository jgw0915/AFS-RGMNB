param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Get-WmiObject Win32_OperatingSystem |
    Select-Object Caption, Version, BuildNumber, OSArchitecture, TotalVisibleMemorySize, FreePhysicalMemory
Get-WmiObject Win32_Processor |
    Select-Object Name, SocketDesignation, NumberOfCores, NumberOfLogicalProcessors
Get-WmiObject Win32_LogicalDisk -Filter 'DriveType=3' |
    Select-Object DeviceID, Size, FreeSpace
Get-WmiObject Win32_VideoController | Select-Object Name, DriverVersion
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
}
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $Python -c "import platform, struct, sys; print(sys.executable, platform.python_version(), struct.calcsize('P') * 8)"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python -c "import numpy, scipy, sklearn, nltk, psutil, threadpoolctl; print(numpy.__version__, scipy.__version__, sklearn.__version__, nltk.__version__, psutil.__version__, threadpoolctl.__version__); print(threadpoolctl.threadpool_info())"
exit $LASTEXITCODE
