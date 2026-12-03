from RMPY.rig import rigMuscleSpline

points = ['C_nose00_reference_pnt', 'C_nose01_reference_pnt', 'C_nose02_reference_pnt']

rigMuscleSpline

new_spline = rigMuscleSpline.MuscleSpline()
new_spline.create_point_base(*points)
# new_spline.create_curve_base('C_muscle_reference_SHP')
new_spline.create_joints_on_curve(1)