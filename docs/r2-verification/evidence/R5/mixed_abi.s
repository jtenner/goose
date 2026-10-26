	.file	"mixed_abi.c"
	.text
	.p2align 4
	.globl	scalar_i
	.type	scalar_i, @function
scalar_i:
.LFB0:
	.cfi_startproc
	xorl	%eax, %eax
	cmpq	$42, %rdi
	sete	%al
	ret
	.cfi_endproc
.LFE0:
	.size	scalar_i, .-scalar_i
	.p2align 4
	.globl	scalar_f
	.type	scalar_f, @function
scalar_f:
.LFB1:
	.cfi_startproc
	xorl	%eax, %eax
	ucomisd	.LC0(%rip), %xmm0
	movl	$0, %edx
	setnp	%al
	cmovne	%edx, %eax
	ret
	.cfi_endproc
.LFE1:
	.size	scalar_f, .-scalar_f
	.p2align 4
	.globl	mixed_in
	.type	mixed_in, @function
mixed_in:
.LFB2:
	.cfi_startproc
	xorl	%eax, %eax
	cmpq	$42, %rdi
	je	.L7
	ret
	.p2align 4,,10
	.p2align 3
.L7:
	ucomisd	.LC0(%rip), %xmm0
	movl	$0, %ecx
	setnp	%al
	cmovne	%ecx, %eax
	ucomisd	.LC1(%rip), %xmm1
	setnp	%dl
	cmovne	%ecx, %edx
	andl	%edx, %eax
	movzbl	%al, %eax
	ret
	.cfi_endproc
.LFE2:
	.size	mixed_in, .-mixed_in
	.p2align 4
	.globl	mixed_out
	.type	mixed_out, @function
mixed_out:
.LFB3:
	.cfi_startproc
	movsd	.LC0(%rip), %xmm0
	movl	$42, %eax
	ret
	.cfi_endproc
.LFE3:
	.size	mixed_out, .-mixed_out
	.section	.rodata.cst8,"aM",@progbits,8
	.align 8
.LC0:
	.long	0
	.long	1074528256
	.align 8
.LC1:
	.long	0
	.long	1075642368
	.ident	"GCC: (Debian 14.2.0-19) 14.2.0"
	.section	.note.GNU-stack,"",@progbits
