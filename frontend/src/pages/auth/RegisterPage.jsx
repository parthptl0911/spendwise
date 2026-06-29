import { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { TrendingUp, Eye, EyeOff, AlertCircle } from 'lucide-react'
import authService from '@/services/authService'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import toast from 'react-hot-toast'

const registerSchema = z
  .object({
    username: z
      .string()
      .min(3, 'Username must be at least 3 characters')
      .max(50, 'Username must be at most 50 characters'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    confirmPassword: z.string().min(1, 'Please confirm your password'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  })

export default function RegisterPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')
  const navigate = useNavigate()

  const [invitationData, setInvitationData] = useState(null)
  const [loadingInvitation, setLoadingInvitation] = useState(true)
  const [invitationError, setInvitationError] = useState(null)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(registerSchema),
  })

  // Validate invitation token on mount
  useEffect(() => {
    if (!token) {
      setInvitationError('No invitation token found. Please use the link from your invitation email.')
      setLoadingInvitation(false)
      return
    }

    const fetchInvitation = async () => {
      try {
        const data = await authService.validateInvitation(token)
        setInvitationData(data)
        // Prefill username
        if (data.temporary_username) {
          setValue('username', data.temporary_username)
        }
      } catch (err) {
        const msg = err?.response?.data?.detail || 'Invalid or expired invitation link.'
        setInvitationError(msg)
      } finally {
        setLoadingInvitation(false)
      }
    }

    fetchInvitation()
  }, [token, setValue])

  const onSubmit = async (values) => {
    setIsSubmitting(true)
    try {
      await authService.completeRegistration({
        token,
        username: values.username,
        password: values.password,
      })
      toast.success('Registration complete! Please sign in.')
      navigate('/login')
    } catch (err) {
      if (err?.response?.status !== 422) {
        toast.error(err?.response?.data?.detail || 'Registration failed. Please try again.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-primary-900 to-slate-900 px-4">
      <div className="w-full max-w-md">
        {/* Brand */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary-600 mb-4 shadow-lg">
            <TrendingUp className="w-9 h-9 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">SpendWise</h1>
          <p className="text-slate-400 mt-1 text-sm">Complete Your Registration</p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-2xl shadow-2xl p-8">
          {loadingInvitation ? (
            <div className="flex flex-col items-center py-8 gap-3">
              <Spinner size="lg" />
              <p className="text-sm text-gray-500">Validating invitation...</p>
            </div>
          ) : invitationError ? (
            <div className="flex flex-col items-center py-6 gap-4">
              <div className="flex items-center justify-center w-12 h-12 rounded-full bg-red-100">
                <AlertCircle className="w-6 h-6 text-red-500" />
              </div>
              <div className="text-center">
                <h3 className="font-semibold text-gray-900 mb-1">Invalid Invitation</h3>
                <p className="text-sm text-gray-500">{invitationError}</p>
              </div>
              <Button variant="secondary" size="sm" onClick={() => navigate('/login')}>
                Back to Login
              </Button>
            </div>
          ) : (
            <>
              <h2 className="text-xl font-semibold text-gray-900 mb-1">Create your account</h2>
              <p className="text-sm text-gray-500 mb-5">
                You were invited as{' '}
                <Badge type="role" value={invitationData?.role} size="sm" />
              </p>

              {/* Read-only email */}
              {invitationData?.email && (
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                  <input
                    type="email"
                    value={invitationData.email}
                    readOnly
                    className="block w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-500 cursor-not-allowed"
                  />
                </div>
              )}

              <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
                <Input
                  label="Username"
                  type="text"
                  placeholder="Choose a username"
                  error={errors.username?.message}
                  required
                  helperText="3–50 characters"
                  {...register('username')}
                />

                <Input
                  label="Password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Create a password"
                  rightIcon={
                    <button
                      type="button"
                      onClick={() => setShowPassword((v) => !v)}
                      className="pointer-events-auto text-gray-400 hover:text-gray-600"
                      tabIndex={-1}
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  }
                  error={errors.password?.message}
                  required
                  helperText="Minimum 8 characters"
                  {...register('password')}
                />

                <Input
                  label="Confirm Password"
                  type={showConfirm ? 'text' : 'password'}
                  placeholder="Repeat your password"
                  rightIcon={
                    <button
                      type="button"
                      onClick={() => setShowConfirm((v) => !v)}
                      className="pointer-events-auto text-gray-400 hover:text-gray-600"
                      tabIndex={-1}
                    >
                      {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  }
                  error={errors.confirmPassword?.message}
                  required
                  {...register('confirmPassword')}
                />

                <Button
                  type="submit"
                  variant="primary"
                  fullWidth
                  loading={isSubmitting}
                  size="lg"
                >
                  {isSubmitting ? 'Creating account...' : 'Complete Registration'}
                </Button>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
