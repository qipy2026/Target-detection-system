from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    default_confidence = models.FloatField(default=0.5, verbose_name='默认置信度阈值')
    default_iou = models.FloatField(default=0.45, verbose_name='默认IoU阈值')
    default_model = models.CharField(max_length=50, default='yolov11n', verbose_name='默认检测模型')
    bio = models.CharField(max_length=200, blank=True, verbose_name='个人简介')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = '用户扩展'
        verbose_name_plural = '用户扩展'

    def __str__(self):
        return f'{self.user.username} 的配置'


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
