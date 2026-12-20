param([ValidateSet("small","medium","large","update","fresh","media")][string]$Tier="small")
$ErrorActionPreference="Stop"
$w="G:/About/output/lab38-isolated"
$s="D:/MovedData/AndroidSdk"
$env:ANDROID_HOME=$s
$env:ANDROID_SDK_ROOT=$s
$env:ANDROID_AVD_HOME="$w/avd"
$env:ANDROID_USER_HOME="$w/user"
$env:ANDROID_EMULATOR_HOME="$w/user"
New-Item -ItemType Directory -Path $env:ANDROID_USER_HOME -Force|Out-Null
$env:Path="$s/platform-tools;$s/emulator;$env:Path"
Set-Location $w
$name="JYX_Lab38_$Tier"
$port=@{small=5600;medium=5602;large=5604;update=5606;fresh=5608;media=5610}[$Tier]
$serial="emulator-$port"
$dir="$w/avd/$name.avd"
if(!(Test-Path "$dir/config.ini")){
 New-Item -ItemType Directory -Force $dir|Out-Null
 (Get-Content "$w/avd/JYX_Lab38.avd/config.ini") -replace '^AvdId=.*$',"AvdId=$name" -replace '^avd.ini.displayname=.*$',"avd.ini.displayname=$name" -replace '^hw.ramSize=.*$',"hw.ramSize=3072" |Set-Content "$dir/config.ini" -Encoding ascii
 @("avd.ini.encoding=UTF-8","path=$dir","target=android-34")|Set-Content "$w/avd/$name.ini" -Encoding ascii
}
$devices=adb.exe devices
if(!($devices -match "^$serial\s")){
 $proc=Start-Process -FilePath "$s/emulator/emulator.exe" -WorkingDirectory $w -ArgumentList @('-avd',$name,'-port',"$port",'-no-window','-no-audio','-no-boot-anim','-gpu','swiftshader_indirect','-no-snapshot','-accel','on','-timezone','Asia/Shanghai') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$w/$Tier.out" -RedirectStandardError "$w/$Tier.err"
 "Starting $name $serial PID $($proc.Id)"
} else {adb.exe -s $serial emu avd name}
