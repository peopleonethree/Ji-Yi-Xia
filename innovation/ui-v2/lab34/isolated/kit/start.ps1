param([ValidateSet("small","medium","large","update","fresh","media")][string]$Tier="small")
$ErrorActionPreference="Stop"
$w="G:/About/output/lab34-isolated"
$s="D:/MovedData/AndroidSdk"
$env:ANDROID_HOME=$s
$env:ANDROID_SDK_ROOT=$s
$env:ANDROID_AVD_HOME="$w/avd"
$env:ANDROID_USER_HOME="$w/user"
$env:Path="$s/platform-tools;$s/emulator;$env:Path"
Set-Location $w
$name="JYX_Lab34_$Tier"
$port=@{small=5614;medium=5616;large=5618;update=5620;fresh=5622;media=5624}[$Tier]
$serial="emulator-$port"
$dir="$w/avd/$name.avd"
if(!(Test-Path "$dir/config.ini")){
 New-Item -ItemType Directory -Force $dir|Out-Null
 (Get-Content "$w/avd/JYX_Lab34.avd/config.ini") -replace '^AvdId=.*$',"AvdId=$name" -replace '^avd.ini.displayname=.*$',"avd.ini.displayname=$name" -replace '^hw.ramSize=.*$',"hw.ramSize=3072" |Set-Content "$dir/config.ini" -Encoding ascii
 @("avd.ini.encoding=UTF-8","path=$dir","target=android-34")|Set-Content "$w/avd/$name.ini" -Encoding ascii
}
$devices=adb.exe devices
if(!($devices -match "^$serial\s")){
 $proc=Start-Process -FilePath "$s/emulator/emulator.exe" -WorkingDirectory $w -ArgumentList @('-avd',$name,'-port',"$port",'-no-window','-no-audio','-no-boot-anim','-gpu','swiftshader_indirect','-no-snapshot','-accel','on','-timezone','Asia/Shanghai') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$w/$Tier.out" -RedirectStandardError "$w/$Tier.err"
 "Starting $name $serial PID $($proc.Id)"
} else {adb.exe -s $serial emu avd name}
