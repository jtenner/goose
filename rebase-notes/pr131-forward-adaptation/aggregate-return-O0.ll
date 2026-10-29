; ModuleID = '/tmp/goose-pr131-diagnosis/aggregate-return.c'
source_filename = "/tmp/goose-pr131-diagnosis/aggregate-return.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.E = type <{ i8, %union.anon }>
%union.anon = type { %struct.anon }
%struct.anon = type { i64 }
%struct.anon.0 = type { i64 }

@.str = private unnamed_addr constant [6 x i8] c"%lld\0A\00", align 1
@result = internal global %struct.E zeroinitializer, align 1

; Function Attrs: noinline nounwind optnone uwtable
define dso_local i32 @main() #0 {
  %1 = alloca %struct.E, align 1
  %2 = alloca %struct.E, align 1
  %3 = getelementptr inbounds i8, ptr %1, i64 8
  store volatile i8 -104, ptr %3, align 1
  %4 = call i64 @get()
  store i64 %4, ptr %2, align 1
  call void @llvm.memcpy.p0.p0.i64(ptr align 1 %1, ptr align 1 %2, i64 9, i1 false)
  %5 = getelementptr inbounds %struct.E, ptr %1, i32 0, i32 1
  %6 = getelementptr inbounds %struct.anon.0, ptr %5, i32 0, i32 0
  %7 = load i64, ptr %6, align 1
  %8 = call i32 (ptr, ...) @printf(ptr noundef @.str, i64 noundef %7)
  ret i32 0
}

; Function Attrs: noinline nounwind optnone uwtable
define internal i64 @get() #0 {
  %1 = alloca %struct.E, align 1
  call void @set()
  call void @llvm.memcpy.p0.p0.i64(ptr align 1 %1, ptr align 1 @result, i64 9, i1 false)
  %2 = load i64, ptr %1, align 1
  ret i64 %2
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: readwrite)
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg) #1

declare i32 @printf(ptr noundef, ...) #2

; Function Attrs: noinline nounwind optnone uwtable
define internal void @set() #0 {
  store i8 1, ptr @result, align 1
  store i64 3, ptr getelementptr inbounds (%struct.E, ptr @result, i32 0, i32 1), align 1
  ret void
}

attributes #0 = { noinline nounwind optnone uwtable "frame-pointer"="all" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { nocallback nofree nounwind willreturn memory(argmem: readwrite) }
attributes #2 = { "frame-pointer"="all" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cmov,+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }

!llvm.module.flags = !{!0, !1, !2, !3, !4}
!llvm.ident = !{!5}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 8, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 2}
!4 = !{i32 7, !"frame-pointer", i32 2}
!5 = !{!"Debian clang version 18.1.8 (18+b1)"}
