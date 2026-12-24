<?php

namespace App\Http\Controllers\Admin;

use App\Enums\Role;
use App\Http\Controllers\Controller;
use App\Http\Requests\UserRequest;
use App\Models\AuditLog;
use App\Models\User;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Illuminate\View\View;

class UserController extends Controller
{
    public function index(Request $request): View
    {
        $this->authorize('viewAny', User::class);

        $users = User::query()
            ->when($request->filled('q'), fn ($q) => $q->where('name', 'like', '%'.$request->string('q').'%')->orWhere('email', 'like', '%'.$request->string('q').'%'))
            ->orderBy('name')
            ->paginate(15)
            ->withQueryString();

        return view('admin.users.index', ['users' => $users]);
    }

    public function create(): View
    {
        $this->authorize('create', User::class);

        return view('admin.users.form', ['user' => new User(['role' => Role::SuperAdmin->value, 'is_active' => true])]);
    }

    public function store(UserRequest $request): RedirectResponse
    {
        $validated = $request->validated();

        $user = User::query()->create([
            ...collect($validated)->except('password')->all(),
            'password' => Hash::make($validated['password']),
            'role' => Role::SuperAdmin->value,
            // Akun yang dibuat admin memakai sandi yang "diketahui orang lain"
            // -> wajib diganti saat login pertama (BSSN: penggantian sandi bawaan).
            'password_changed_at' => null,
        ]);

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'user.created',
            'subject_type' => 'user',
            'subject_id' => $user->id,
            'description' => 'Membuat pengguna: '.$user->email.' ('.$user->role->label().')',
        ]);

        return redirect()->route('admin.users.index')->with('status', 'Pengguna berhasil dibuat.');
    }

    public function edit(User $user): View
    {
        $this->authorize('update', $user);

        return view('admin.users.form', ['user' => $user]);
    }

    public function update(UserRequest $request, User $user): RedirectResponse
    {
        $validated = $request->validated();
        $data = collect($validated)->except('password')->all();

        if (! empty($validated['password'] ?? null)) {
            $data['password'] = Hash::make($validated['password']);
            $data['password_changed_at'] = null;
        }

        $wasActive = $user->is_active;
        $user->update($data);

        // BSSN Tanggap Insiden — Isolasi Cepat: menonaktifkan akun (atau
        // mengganti sandinya) langsung memutus SEMUA sesi aktif milik akun itu.
        if (! $user->refresh()->is_active && $wasActive) {
            $this->killSessions($user);
            AuditLog::record([
                'user_id' => $request->user()->id,
                'action' => 'user.deactivated',
                'subject_type' => 'user',
                'subject_id' => $user->id,
                'description' => 'Menonaktifkan akun & memutus seluruh sesi: '.$user->email,
            ]);
        }

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'user.updated',
            'subject_type' => 'user',
            'subject_id' => $user->id,
            'description' => 'Memperbarui pengguna: '.$user->email,
        ]);

        return redirect()->route('admin.users.index')->with('status', 'Pengguna berhasil diperbarui.');
    }

    /** Putus seluruh sesi database milik akun (database session driver). */
    protected function killSessions(User $user): void
    {
        DB::table('sessions')->where('user_id', $user->id)->delete();
    }

    public function destroy(Request $request, User $user): RedirectResponse
    {
        if ($user->id === $request->user()->id) {
            return redirect()->back()->withErrors('Anda tidak dapat menghapus akun sendiri.');
        }

        $email = $user->email;
        $this->killSessions($user);
        $user->delete();

        AuditLog::record([
            'user_id' => $request->user()->id,
            'action' => 'user.deleted',
            'subject_type' => 'user',
            'subject_id' => $user->id,
            'description' => 'Menghapus pengguna: '.$email,
        ]);

        return redirect()->route('admin.users.index')->with('status', 'Pengguna dihapus.');
    }
}
