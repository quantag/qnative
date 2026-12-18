! SPDX-License-Identifier: Apache-2.0
! Copyright 2026 Quantag IT Solutions GmbH
!
! QNative for Fortran (Elmer, Nek5000 and any Fortran program): the calls of qnative_scientific.h.
!
!   use qnative_scientific
!   call qns_solve(a, b, x, ok)                          ! x from A x = b, A an n x n array, n up to 32
!   call qns_solve(a, b, x, ok, backend='simulator', iterations=200, residual=r, message=m)
!   call qns_random(r, ok)                               ! fills r(:) with numbers from 0 to 1 from measured qubits
!   call qns_random(r, ok, backend='ibm')
!
! ok is .true. when the call ran; otherwise message (if given) says why. Compile this file with the program, link
! qnative_scientific.c and libqarm (-lqarm).
module qnative_scientific
  use, intrinsic :: iso_c_binding
  implicit none
  private
  public :: qns_solve, qns_random, qns_version

  type, bind(c) :: qns_info_c
    integer(c_int) :: unknowns, qubits, terms, parameters, solves
    real(c_double) :: cost, residual
  end type

  interface
    function c_solve(n, a, b, x, backend, iterations, info, error, len) bind(c, name='qns_solve') result(ok)
      import :: c_int, c_double, c_char, c_size_t, qns_info_c
      integer(c_int), value :: n, iterations
      real(c_double), intent(in) :: a(*), b(*)
      real(c_double), intent(out) :: x(*)
      character(kind=c_char), intent(in) :: backend(*)
      type(qns_info_c), intent(out) :: info
      character(kind=c_char), intent(out) :: error(*)
      integer(c_size_t), value :: len
      integer(c_int) :: ok
    end function
    function c_random(count, out, backend, error, len) bind(c, name='qns_random') result(ok)
      import :: c_int, c_double, c_char, c_size_t
      integer(c_int), value :: count
      real(c_double), intent(out) :: out(*)
      character(kind=c_char), intent(in) :: backend(*)
      character(kind=c_char), intent(out) :: error(*)
      integer(c_size_t), value :: len
      integer(c_int) :: ok
    end function
    function c_version() bind(c, name='qns_version') result(p)
      import :: c_ptr
      type(c_ptr) :: p
    end function
    function c_strlen(s) bind(c, name='strlen') result(n)
      import :: c_ptr, c_size_t
      type(c_ptr), value :: s
      integer(c_size_t) :: n
    end function
  end interface

contains

  function c_text(s) result(t)
    character(len=*), intent(in) :: s
    character(kind=c_char) :: t(len_trim(s) + 1)
    integer :: i
    do i = 1, len_trim(s)
      t(i) = s(i:i)
    end do
    t(len_trim(s) + 1) = c_null_char
  end function

  subroutine f_text(error, message)
    character(kind=c_char), intent(in) :: error(:)
    character(len=*), intent(inout) :: message
    integer :: i
    message = ''
    do i = 1, min(size(error), len(message))
      if (error(i) == c_null_char) exit
      message(i:i) = error(i)
    end do
  end subroutine

  ! x from A x = b. a(i, j) is A(i, j); n = size(b), up to 32
  subroutine qns_solve(a, b, x, ok, backend, iterations, residual, cost, message)
    real(c_double), intent(in) :: a(:, :), b(:)
    real(c_double), intent(out) :: x(:)
    logical, intent(out) :: ok
    character(len=*), intent(in), optional :: backend
    integer, intent(in), optional :: iterations
    real(c_double), intent(out), optional :: residual, cost
    character(len=*), intent(inout), optional :: message
    real(c_double), allocatable :: rows(:)
    character(kind=c_char) :: error(600)
    type(qns_info_c) :: info
    integer(c_int) :: n, it
    n = int(size(b), c_int)
    ok = .false.
    if (size(a, 1) /= n .or. size(a, 2) /= n .or. size(x) < n) then
      if (present(message)) message = 'qns_solve: A must be n x n and x have n elements, n = size(b)'
      return
    end if
    rows = reshape(transpose(a), [n * n])                 ! row by row, as C reads it
    it = 0
    if (present(iterations)) it = int(iterations, c_int)
    if (present(backend)) then
      ok = c_solve(n, rows, b, x, c_text(backend), it, info, error, int(size(error), c_size_t)) /= 0
    else
      ok = c_solve(n, rows, b, x, c_text(''), it, info, error, int(size(error), c_size_t)) /= 0
    end if
    if (ok) then
      if (present(residual)) residual = info%residual
      if (present(cost)) cost = info%cost
    else if (present(message)) then
      call f_text(error, message)
    end if
  end subroutine

  ! r(:) filled with numbers, each at least 0 and less than 1, from measured qubits
  subroutine qns_random(r, ok, backend, message)
    real(c_double), intent(out) :: r(:)
    logical, intent(out) :: ok
    character(len=*), intent(in), optional :: backend
    character(len=*), intent(inout), optional :: message
    character(kind=c_char) :: error(600)
    if (present(backend)) then
      ok = c_random(int(size(r), c_int), r, c_text(backend), error, int(size(error), c_size_t)) /= 0
    else
      ok = c_random(int(size(r), c_int), r, c_text(''), error, int(size(error), c_size_t)) /= 0
    end if
    if (.not. ok .and. present(message)) call f_text(error, message)
  end subroutine

  ! what is loaded: "QNative for C 1.5 (libqarm 1.0.0, QISA 1.5); backend exact: ..."
  function qns_version() result(text)
    character(len=:), allocatable :: text
    type(c_ptr) :: p
    character(kind=c_char), pointer :: s(:)
    integer :: i, n
    p = c_version()
    n = int(c_strlen(p))
    call c_f_pointer(p, s, [n])
    allocate(character(len=n) :: text)
    do i = 1, n
      text(i:i) = s(i)
    end do
  end function

end module qnative_scientific
